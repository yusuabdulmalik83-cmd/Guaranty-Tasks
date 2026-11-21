from django.urls import path

from .settings_views import AdminSystemSettingDetailView, AdminSystemSettingListCreateView

urlpatterns = [
    path("", AdminSystemSettingListCreateView.as_view(), name="admin-system-setting-list-create"),
    path("<str:key>/", AdminSystemSettingDetailView.as_view(), name="admin-system-setting-detail"),
]
