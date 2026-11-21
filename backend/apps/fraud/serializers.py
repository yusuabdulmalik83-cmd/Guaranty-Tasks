from rest_framework import serializers

from .models import Device, LoginAttempt, SecurityEvent


class SecurityEventSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, allow_null=True)

    class Meta:
        model = SecurityEvent
        fields = [
            "id",
            "user",
            "user_email",
            "event_type",
            "points_awarded",
            "description",
            "ip_address",
            "user_agent",
            "metadata",
            "resolved",
            "resolved_by",
            "resolved_at",
            "resolution_notes",
            "created_at",
        ]
        read_only_fields = fields


class ResolveSecurityEventSerializer(serializers.Serializer):
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class RiskProfileSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    email = serializers.EmailField()
    risk_score = serializers.IntegerField()
    risk_level = serializers.CharField()
    device_count = serializers.IntegerField()
    unresolved_event_count = serializers.IntegerField()


class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ["id", "fingerprint", "user_agent", "login_count", "last_seen_at", "is_trusted", "created_at"]
        read_only_fields = fields


class LoginAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginAttempt
        fields = ["id", "email", "ip_address", "user_agent", "was_successful", "created_at"]
        read_only_fields = fields
