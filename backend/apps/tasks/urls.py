from django.urls import path

from . import views

urlpatterns = [
    path("", views.TaskListView.as_view(), name="task-list"),
    path("<uuid:pk>/", views.TaskDetailView.as_view(), name="task-detail"),
    path("<uuid:task_id>/start/", views.StartTaskView.as_view(), name="task-start"),
]
