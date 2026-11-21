from rest_framework import serializers

from .models import Referral


class ReferralSerializer(serializers.ModelSerializer):
    referred_user_email = serializers.CharField(source="referred_user.email", read_only=True)

    class Meta:
        model = Referral
        fields = ["id", "referred_user_email", "status", "qualified_at", "rewarded_at", "created_at"]
        read_only_fields = fields


class ReferralSummarySerializer(serializers.Serializer):
    referral_code = serializers.CharField()
    total_referred = serializers.IntegerField()
    total_rewarded = serializers.IntegerField()
    total_earned = serializers.DecimalField(max_digits=12, decimal_places=2)


class AdminReferralSerializer(serializers.ModelSerializer):
    referrer_email = serializers.CharField(source="referrer.email", read_only=True)
    referred_user_email = serializers.CharField(source="referred_user.email", read_only=True)

    class Meta:
        model = Referral
        fields = [
            "id",
            "referrer",
            "referrer_email",
            "referred_user",
            "referred_user_email",
            "status",
            "qualifying_submission",
            "qualified_at",
            "rewarded_at",
            "blocked_reason",
            "created_at",
        ]
        read_only_fields = fields


class BlockReferralSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255)
