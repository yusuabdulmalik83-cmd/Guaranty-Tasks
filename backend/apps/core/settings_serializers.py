from rest_framework import serializers

from .models import SystemSetting


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ["id", "key", "value", "description", "updated_by", "created_at", "updated_at"]
        read_only_fields = ["id", "updated_by", "created_at", "updated_at"]

    def validate_key(self, value):
        return value.strip().upper().replace(" ", "_")
