from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions

from apps.core.permissions import IsAdminRole

from .models import AuditLog
from .serializers import AuditLogSerializer


class AdminAuditLogListView(generics.ListAPIView):
    """GET /api/v1/admin/audit-logs/ — ADMIN/SUPER_ADMIN only. Viewing the
    audit trail itself is treated as a general-administration capability,
    not something MODERATOR/FINANCE/SUPPORT need for their own review
    workflows.
    """

    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["action", "target_type", "actor"]
    queryset = AuditLog.objects.all().order_by("-created_at")
