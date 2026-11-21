from rest_framework import serializers

from .models import AdminRole, User


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "status",
            "is_email_verified",
            "admin_role",
            "referral_code",
            "risk_score",
            "risk_level",
            "date_joined",
        ]
        read_only_fields = fields


class SuspendUserSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class AssignRoleSerializer(serializers.Serializer):
    admin_role = serializers.ChoiceField(choices=AdminRole.choices, allow_null=True)
