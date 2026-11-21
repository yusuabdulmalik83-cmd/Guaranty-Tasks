from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsActiveAccount, IsAdminRole
from apps.submissions.serializers import TaskSubmissionSerializer
from apps.submissions.services import SubmissionService

from .models import Task, TaskStatus
from .serializers import TaskAdminSerializer, TaskDetailSerializer, TaskListSerializer
from .services import TaskQueryService
from .signals import task_published


class TaskListView(generics.ListAPIView):
    serializer_class = TaskListSerializer
    permission_classes = [permissions.IsAuthenticated, IsActiveAccount]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["category"]
    search_fields = ["title", "description"]
    ordering_fields = ["reward_amount", "created_at"]

    def get_queryset(self):
        return TaskQueryService.available_tasks_queryset()


class TaskDetailView(generics.RetrieveAPIView):
    serializer_class = TaskDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsActiveAccount]

    def get_queryset(self):
        return TaskQueryService.available_tasks_queryset()


class StartTaskView(APIView):
    """POST /api/v1/tasks/{task_id}/start/ — creates the TaskSubmission.

    Lives here rather than in `submissions` because it's a task-scoped
    action from the URL/UX perspective; the actual limit-checking and
    row-locking logic lives in SubmissionService, which owns that domain.
    """

    permission_classes = [permissions.IsAuthenticated, IsActiveAccount]
    throttle_scope = "submissions"

    def post(self, request, task_id):
        submission = SubmissionService.start_task(user=request.user, task_id=task_id)
        return Response(TaskSubmissionSerializer(submission).data, status=status.HTTP_201_CREATED)


class AdminTaskListCreateView(generics.ListCreateAPIView):
    """ADMIN/SUPER_ADMIN — task management is general administration, not
    a specialized MODERATOR/FINANCE concern (see apps.core.permissions
    for the full role→capability mapping).
    """

    queryset = Task.objects.all().order_by("-created_at")
    serializer_class = TaskAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "category"]
    search_fields = ["title"]

    def perform_create(self, serializer):
        task = serializer.save(created_by=self.request.user)
        AuditService.log(
            actor=self.request.user,
            action="task.create",
            target_type="task",
            target_id=task.id,
            metadata={"title": task.title, "status": task.status},
            ip_address=getattr(self.request, "client_ip", None),
        )
        if task.status == TaskStatus.ACTIVE:
            task_published.send(sender=self.__class__, task=task)


class AdminTaskDetailView(generics.RetrieveUpdateAPIView):
    queryset = Task.objects.all()
    serializer_class = TaskAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        task = serializer.save()
        AuditService.log(
            actor=self.request.user,
            action="task.update",
            target_type="task",
            target_id=task.id,
            metadata={"status": task.status},
            ip_address=getattr(self.request, "client_ip", None),
        )
        if old_status != TaskStatus.ACTIVE and task.status == TaskStatus.ACTIVE:
            task_published.send(sender=self.__class__, task=task)
