from django.urls import path

from .views import AdminAnnouncementView

urlpatterns = [
    path("announce/", AdminAnnouncementView.as_view(), name="admin-notification-announce"),
]
