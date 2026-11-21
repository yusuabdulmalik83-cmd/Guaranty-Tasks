from decimal import Decimal

from rest_framework import serializers

from .models import DestinationType, Withdrawal


class RequestWithdrawalSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    destination_type = serializers.ChoiceField(choices=DestinationType.choices)
    destination_details = serializers.DictField()


class WithdrawalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Withdrawal
        fields = [
            "id",
            "amount",
            "destination_type",
            "status",
            "provider_transaction_id",
            "rejection_reason",
            "created_at",
            "reviewed_at",
            "paid_at",
        ]
        read_only_fields = fields


class AdminWithdrawalSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = Withdrawal
        fields = [
            "id",
            "user",
            "user_email",
            "amount",
            "destination_type",
            "destination_details",
            "status",
            "reviewed_by",
            "reviewed_at",
            "rejection_reason",
            "provider_transaction_id",
            "paid_at",
            "created_at",
        ]
        read_only_fields = fields


class RejectWithdrawalSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)
