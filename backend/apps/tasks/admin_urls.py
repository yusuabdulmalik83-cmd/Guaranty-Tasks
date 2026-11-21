from django.urls import path

from . import views

urlpatterns = [
    path("", views.AdminTaskListCreateView.as_view(), name="admin-task-list-create"),
    path("<uuid:pk>/", views.AdminTaskDetailView.as_view(), name="admin-task-detail"),
]
