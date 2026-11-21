from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsAdminRole, IsSuperAdmin, IsSupportOrAdminRole

from . import admin_serializers as ser
from .admin_services import UserAdminService
from .models import User


class AdminUserListView(generics.ListAPIView):
    """SUPPORT can look up users (read-only) for support tickets;
    ADMIN/SUPER_ADMIN have the same read access plus the mutating
    endpoints below, which SUPPORT does not.
    """

    serializer_class = ser.AdminUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsSupportOrAdminRole]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ["status", "admin_role", "is_email_verified"]
    search_fields = ["email", "full_name", "referral_code"]
    queryset = User.objects.all().order_by("-date_joined")


class AdminUserDetailView(generics.RetrieveAPIView):
    serializer_class = ser.AdminUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsSupportOrAdminRole]
    queryset = User.objects.all()


class AdminSuspendUserView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def post(self, request, user_id):
        serializer = ser.SuspendUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = UserAdminService.suspend(
            target_user_id=user_id, admin_user=request.user, reason=serializer.validated_data["reason"]
        )
        AuditService.log(
            actor=request.user,
            action="user.suspend",
            target_type="user",
            target_id=user.id,
            metadata={"reason": serializer.validated_data["reason"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminUserSerializer(user).data)


class AdminReactivateUserView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def post(self, request, user_id):
        user = UserAdminService.reactivate(target_user_id=user_id, admin_user=request.user)
        AuditService.log(
            actor=request.user,
            action="user.reactivate",
            target_type="user",
            target_id=user.id,
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminUserSerializer(user).data)


class AdminAssignRoleView(APIView):
    """SUPER_ADMIN only — see require_admin_roles' docstring (apps.core.permissions)
    for why role assignment doesn't get delegated to plain ADMIN.
    """

    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, user_id):
        serializer = ser.AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = UserAdminService.assign_role(
            target_user_id=user_id,
            admin_role=serializer.validated_data["admin_role"],
            admin_user=request.user,
        )
        AuditService.log(
            actor=request.user,
            action="user.assign_role",
            target_type="user",
            target_id=user.id,
            metadata={"new_role": serializer.validated_data["admin_role"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminUserSerializer(user).data, status=status.HTTP_200_OK)
