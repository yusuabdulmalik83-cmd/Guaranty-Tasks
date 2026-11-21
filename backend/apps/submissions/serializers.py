from rest_framework import serializers

from .models import TaskSubmission, validate_proof_file


class TaskSubmissionSerializer(serializers.ModelSerializer):
    task_title = serializers.CharField(source="task.title", read_only=True)

    class Meta:
        model = TaskSubmission
        fields = [
            "id",
            "task",
            "task_title",
            "status",
            "proof_text",
            "proof_url",
            "proof_reference_id",
            "proof_screenshot",
            "started_at",
            "submitted_at",
            "reviewed_at",
            "rejection_reason",
        ]
        read_only_fields = [
            "id",
            "task",
            "task_title",
            "status",
            "started_at",
            "submitted_at",
            "reviewed_at",
            "rejection_reason",
        ]


class SubmitProofSerializer(serializers.Serializer):
    proof_text = serializers.CharField(required=False, allow_blank=True, default="")
    proof_url = serializers.URLField(required=False, allow_blank=True, default="")
    proof_reference_id = serializers.CharField(required=False, allow_blank=True, default="", max_length=100)
    proof_screenshot = serializers.FileField(required=False)

    def validate_proof_screenshot(self, value):
        validate_proof_file(value)
        return value


class RejectSubmissionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class AdminSubmissionSerializer(serializers.ModelSerializer):
    task_title = serializers.CharField(source="task.title", read_only=True)
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = TaskSubmission
        fields = [
            "id",
            "task",
            "task_title",
            "user",
            "user_email",
            "status",
            "proof_text",
            "proof_url",
            "proof_reference_id",
            "proof_screenshot",
            "started_at",
            "submitted_at",
            "reviewed_at",
            "reviewed_by",
            "rejection_reason",
        ]
        read_only_fields = fields
