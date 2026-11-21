from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsModeratorRole
from apps.users.models import User

from . import serializers as ser
from .models import Device, LoginAttempt, SecurityEvent
from .services import FraudService


class AdminSecurityEventListView(generics.ListAPIView):
    """MODERATOR/SUPER_ADMIN — security event review sits with the same
    role as submission/referral review (see apps.core.permissions for the
    full role→capability mapping).
    """

    serializer_class = ser.SecurityEventSerializer
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["resolved", "event_type", "user"]
    queryset = SecurityEvent.objects.all().order_by("-created_at")


class AdminResolveSecurityEventView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def post(self, request, event_id):
        serializer = ser.ResolveSecurityEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = FraudService.resolve_event(
            event_id=event_id, admin_user=request.user, notes=serializer.validated_data["notes"]
        )
        AuditService.log(
            actor=request.user,
            action="security_event.resolve",
            target_type="security_event",
            target_id=event.id,
            metadata={"notes": serializer.validated_data["notes"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.SecurityEventSerializer(event).data)


class AdminUserRiskProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        profile = {
            "user_id": user.id,
            "email": user.email,
            "risk_score": user.risk_score,
            "risk_level": user.risk_level,
            "device_count": Device.objects.filter(user=user).count(),
            "unresolved_event_count": SecurityEvent.objects.filter(user=user, resolved=False).count(),
        }
        return Response(ser.RiskProfileSerializer(profile).data)


class AdminUserDevicesView(generics.ListAPIView):
    serializer_class = ser.DeviceSerializer
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def get_queryset(self):
        return Device.objects.filter(user_id=self.kwargs["user_id"]).order_by("-last_seen_at")


class AdminUserLoginAttemptsView(generics.ListAPIView):
    serializer_class = ser.LoginAttemptSerializer
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def get_queryset(self):
        return LoginAttempt.objects.filter(user_id=self.kwargs["user_id"]).order_by("-created_at")
