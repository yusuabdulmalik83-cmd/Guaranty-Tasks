from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsAdminRole
from apps.users.models import User, UserStatus

from . import serializers as ser
from .models import Notification, NotificationType
from .services import NotificationService


class NotificationListView(generics.ListAPIView):
    serializer_class = ser.NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["is_read", "notification_type"]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by("-created_at")


class MarkNotificationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, notification_id):
        notification = NotificationService.mark_read(notification_id=notification_id, user=request.user)
        return Response(ser.NotificationSerializer(notification).data)


class MarkAllNotificationsReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        count = NotificationService.mark_all_read(user=request.user)
        return Response({"marked_read": count})


class NotificationPreferenceView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        preference = NotificationService.get_or_create_preference(request.user)
        return Response(ser.NotificationPreferenceSerializer(preference).data)

    def patch(self, request):
        serializer = ser.UpdateNotificationPreferenceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        preference = NotificationService.update_preference(
            user=request.user, email_enabled=serializer.validated_data["email_enabled"]
        )
        return Response(ser.NotificationPreferenceSerializer(preference).data)


class AdminAnnouncementView(APIView):
    """POST /api/v1/admin/notifications/announce/ — ADMIN/SUPER_ADMIN.
    Broadcasts a SYSTEM_ANNOUNCEMENT to every ACTIVE user. General
    administration, same role tier as task management.
    """

    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def post(self, request):
        serializer = ser.AnnouncementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        recipients = User.objects.filter(status=UserStatus.ACTIVE)
        count = NotificationService.broadcast(
            notification_type=NotificationType.SYSTEM_ANNOUNCEMENT,
            title=serializer.validated_data["title"],
            message=serializer.validated_data["message"],
            user_queryset=recipients,
        )
        AuditService.log(
            actor=request.user,
            action="notification.announce",
            target_type="broadcast",
            metadata={"title": serializer.validated_data["title"], "recipient_count": count},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response({"recipients_notified": count}, status=status.HTTP_201_CREATED)
