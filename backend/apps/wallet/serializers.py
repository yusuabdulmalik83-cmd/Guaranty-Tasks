from rest_framework import serializers

from .models import WalletTransaction


class WalletSummarySerializer(serializers.Serializer):
    balance = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_earned = serializers.DecimalField(max_digits=12, decimal_places=2)
    pending_rewards = serializers.DecimalField(max_digits=12, decimal_places=2)


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = ["id", "transaction_type", "amount", "balance_after", "description", "created_at"]
        read_only_fields = fields


class AdminAdjustmentSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    reason = serializers.CharField(max_length=255)

    def validate_amount(self, value):
        if value == 0:
            raise serializers.ValidationError("Adjustment amount cannot be zero.")
        return value


class AdminWalletTransactionSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="wallet.user.email", read_only=True)

    class Meta:
        model = WalletTransaction
        fields = [
            "id",
            "wallet",
            "user_email",
            "transaction_type",
            "amount",
            "balance_after",
            "description",
            "created_by",
            "created_at",
        ]
        read_only_fields = fields
