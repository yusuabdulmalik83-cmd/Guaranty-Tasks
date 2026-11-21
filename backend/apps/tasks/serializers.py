from rest_framework import serializers

from .models import Task, VerificationMethod


class TaskListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "category",
            "reward_amount",
            "target_url",
            "proof_required",
            "starts_at",
            "ends_at",
        ]


class TaskDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "category",
            "reward_amount",
            "instructions",
            "target_url",
            "proof_required",
            "proof_instructions",
            "starts_at",
            "ends_at",
        ]


class TaskAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "category",
            "reward_amount",
            "instructions",
            "target_url",
            "starts_at",
            "ends_at",
            "daily_limit",
            "max_completions",
            "proof_required",
            "proof_instructions",
            "verification_method",
            "counts_toward_referral",
            "status",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def validate_verification_method(self, value):
        if value == VerificationMethod.EXTERNAL_API:
            raise serializers.ValidationError(
                "External API verification isn't implemented yet — use MANUAL_REVIEW. "
                "Selecting this would falsely claim automatic verification."
            )
        return value
