from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminUser

from .services import DashboardService


class AdminDashboardView(APIView):
    """GET /api/v1/admin/dashboard/ — every admin role can view this
    (base IsAdminUser, not a narrowed role gate): it's read-only aggregate
    counts, not a mutating or sensitive per-record action, so there's no
    least-privilege reason to restrict it to specific roles the way the
    mutating endpoints elsewhere are restricted.
    """

    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    def get(self, request):
        return Response(DashboardService.summary())
