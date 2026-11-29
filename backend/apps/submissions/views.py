from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsActiveAccount, IsModeratorRole

from . import serializers as ser
from .models import TaskSubmission
from .services import SubmissionService


class SubmitProofView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsActiveAccount]
    throttle_scope = "submissions"

    def post(self, request, submission_id):
        serializer = ser.SubmitProofSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = SubmissionService.submit_proof(
            user=request.user,
            submission_id=submission_id,
            proof_text=serializer.validated_data.get("proof_text", ""),
            proof_url=serializer.validated_data.get("proof_url", ""),
            proof_reference_id=serializer.validated_data.get("proof_reference_id", ""),
            proof_screenshot=serializer.validated_data.get("proof_screenshot"),
        )
        return Response(ser.TaskSubmissionSerializer(submission).data)


class CompleteTaskView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsActiveAccount]
    throttle_scope = "submissions"

    def post(self, request, submission_id):
        submission = SubmissionService.complete_without_proof(
            user=request.user,
            submission_id=submission_id,
        )
        AuditService.log(
            actor=request.user,
            action="submission.complete_without_proof",
            target_type="task_submission",
            target_id=submission.id,
            metadata={"task_id": str(submission.task_id)},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.TaskSubmissionSerializer(submission).data)


class MySubmissionListView(generics.ListAPIView):
    serializer_class = ser.TaskSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "task"]

    def get_queryset(self):
        return TaskSubmission.objects.filter(user=self.request.user).order_by("-created_at")


class MySubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = ser.TaskSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return TaskSubmission.objects.filter(user=self.request.user)


class AdminSubmissionListView(generics.ListAPIView):
    """MODERATOR/SUPER_ADMIN — submission review is the MODERATOR role's
    core responsibility (see apps.core.permissions for the full
    role→capability mapping).
    """

    serializer_class = ser.AdminSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "task", "user"]
    queryset = TaskSubmission.objects.all().order_by("-created_at")


class AdminSubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = ser.AdminSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]
    queryset = TaskSubmission.objects.all()


class AdminMarkUnderReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def post(self, request, submission_id):
        submission = SubmissionService.mark_under_review(submission_id=submission_id, admin_user=request.user)
        AuditService.log(
            actor=request.user,
            action="submission.mark_under_review",
            target_type="task_submission",
            target_id=submission.id,
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminSubmissionSerializer(submission).data)


class AdminApproveSubmissionView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def post(self, request, submission_id):
        submission = SubmissionService.approve(submission_id=submission_id, admin_user=request.user)
        AuditService.log(
            actor=request.user,
            action="submission.approve",
            target_type="task_submission",
            target_id=submission.id,
            metadata={"task_id": str(submission.task_id)},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminSubmissionSerializer(submission).data)


class AdminRejectSubmissionView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def post(self, request, submission_id):
        serializer = ser.RejectSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = SubmissionService.reject(
            submission_id=submission_id,
            admin_user=request.user,
            reason=serializer.validated_data["reason"],
        )
        AuditService.log(
            actor=request.user,
            action="submission.reject",
            target_type="task_submission",
            target_id=submission.id,
            metadata={"reason": serializer.validated_data["reason"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminSubmissionSerializer(submission).data)
