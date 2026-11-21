from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView as BaseTokenRefreshView

from apps.users.models import User

from . import serializers as ser
from .exceptions import InvalidOTPError
from .services import (
    ChangePasswordService,
    OTPService,
    PasswordResetService,
    RegistrationService,
)
from .signals import login_attempted

# Generic responses used for endpoints that must never reveal whether a
# given email address has an account (resend-otp, forgot-password).
_GENERIC_SENT_MESSAGE = {"message": "If an account exists, a new code has been sent."}
_GENERIC_RESET_MESSAGE = {"message": "If an account exists, password reset instructions have been sent."}


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = ser.RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = RegistrationService.register(
            full_name=serializer.validated_data["full_name"],
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            referral_code=serializer.validated_data.get("referral_code") or None,
            ip_address=getattr(request, "client_ip", None),
            user_agent=getattr(request, "client_user_agent", ""),
        )
        return Response(
            {
                "message": "Registration successful. Check your email for a verification code.",
                "user": {"id": str(user.id), "email": user.email, "full_name": user.full_name},
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "otp"

    def post(self, request):
        serializer = ser.VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = User.objects.get(email__iexact=serializer.validated_data["email"])
        except User.DoesNotExist:
            raise InvalidOTPError()

        OTPService.verify_email(user=user, code=serializer.validated_data["otp"])

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "message": "Email verified successfully.",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {"id": str(user.id), "email": user.email, "full_name": user.full_name},
            }
        )


class ResendOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "otp-resend"

    def post(self, request):
        serializer = ser.ResendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = User.objects.get(email__iexact=serializer.validated_data["email"])
        except User.DoesNotExist:
            return Response(_GENERIC_SENT_MESSAGE)

        if user.is_email_verified:
            return Response(_GENERIC_SENT_MESSAGE)

        OTPService.issue_email_verification(user, enforce_cooldown=True)
        return Response(_GENERIC_SENT_MESSAGE)


class LoginView(APIView):
    """Email/password login. Wraps simplejwt's TokenObtainPairSerializer
    (via LoginSerializer) so the account-status checks in the service layer
    run before tokens are issued.
    """

    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = ser.LoginSerializer(data=request.data)
        ip_address = getattr(request, "client_ip", None)
        user_agent = getattr(request, "client_user_agent", "")
        email = str(request.data.get("email", ""))

        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            login_attempted.send(
                sender=self.__class__,
                email=email,
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                user=getattr(serializer, "user", None),
            )
            raise

        login_attempted.send(
            sender=self.__class__,
            email=email,
            ip_address=ip_address,
            user_agent=user_agent,
            success=True,
            user=serializer.user,
        )
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class TokenRefreshView(BaseTokenRefreshView):
    throttle_scope = "auth"


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ser.LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message": "Logged out successfully."}, status=status.HTTP_205_RESET_CONTENT)


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "password-reset"

    def post(self, request):
        serializer = ser.ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PasswordResetService.request_reset(email=serializer.validated_data["email"])
        return Response(_GENERIC_RESET_MESSAGE)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "password-reset"

    def post(self, request):
        serializer = ser.ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PasswordResetService.confirm_reset(
            email=serializer.validated_data["email"],
            code=serializer.validated_data["code"],
            new_password=serializer.validated_data["new_password"],
        )
        return Response({"message": "Password reset successfully. Please log in with your new password."})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ser.ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ChangePasswordService.change_password(
            user=request.user,
            old_password=serializer.validated_data["old_password"],
            new_password=serializer.validated_data["new_password"],
        )
        return Response({"message": "Password changed successfully."})
