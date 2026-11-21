from django.urls import path

from . import admin_views as views

urlpatterns = [
    path("", views.AdminUserListView.as_view(), name="admin-user-list"),
    path("<uuid:pk>/", views.AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("<uuid:user_id>/suspend/", views.AdminSuspendUserView.as_view(), name="admin-user-suspend"),
    path("<uuid:user_id>/reactivate/", views.AdminReactivateUserView.as_view(), name="admin-user-reactivate"),
    path("<uuid:user_id>/assign-role/", views.AdminAssignRoleView.as_view(), name="admin-user-assign-role"),
]
