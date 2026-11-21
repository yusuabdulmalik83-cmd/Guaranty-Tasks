from django.urls import path

from . import views

urlpatterns = [
    path("", views.NotificationListView.as_view(), name="notification-list"),
    path("read-all/", views.MarkAllNotificationsReadView.as_view(), name="notification-mark-all-read"),
    path("<uuid:notification_id>/read/", views.MarkNotificationReadView.as_view(), name="notification-mark-read"),
    path("preferences/", views.NotificationPreferenceView.as_view(), name="notification-preferences"),
]
