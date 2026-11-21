from django.urls import path

from . import views

urlpatterns = [
    path("events/", views.AdminSecurityEventListView.as_view(), name="admin-fraud-events"),
    path("events/<uuid:event_id>/resolve/", views.AdminResolveSecurityEventView.as_view(), name="admin-fraud-resolve"),
    path("users/<uuid:user_id>/risk/", views.AdminUserRiskProfileView.as_view(), name="admin-fraud-user-risk"),
    path("users/<uuid:user_id>/devices/", views.AdminUserDevicesView.as_view(), name="admin-fraud-user-devices"),
    path(
        "users/<uuid:user_id>/login-attempts/",
        views.AdminUserLoginAttemptsView.as_view(),
        name="admin-fraud-user-logins",
    ),
]
