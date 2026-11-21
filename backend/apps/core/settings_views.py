from rest_framework import generics, permissions

from .models import SystemSetting
from .permissions import IsSuperAdmin
from .settings_serializers import SystemSettingSerializer


class AdminSystemSettingListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/v1/admin/settings/ — SUPER_ADMIN only. Deliberately
    the most restricted role gate in the admin API: a system setting can
    affect global app behavior in ways a single ADMIN account shouldn't be
    able to change unilaterally.
    """

    queryset = SystemSetting.objects.all().order_by("key")
    serializer_class = SystemSettingSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)


class AdminSystemSettingDetailView(generics.RetrieveUpdateAPIView):
    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    lookup_field = "key"

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)
