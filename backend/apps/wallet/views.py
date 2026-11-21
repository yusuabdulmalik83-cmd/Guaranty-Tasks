from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsFinanceRole
from apps.users.models import User

from . import serializers as ser
from .exceptions import UserNotFoundError
from .models import TransactionType, WalletTransaction
from .services import WalletService


class WalletSummaryView(APIView):
    """GET /api/v1/wallet/ — balance + total earned + pending rewards, the
    numbers the user dashboard needs. Deliberately a plain function-style
    view rather than tied to the Wallet model/serializer directly, since
    `total_earned` and `pending_rewards` aren't wallet fields — they're
    computed by WalletService.summary().
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        summary = WalletService.summary(request.user)
        serializer = ser.WalletSummarySerializer(summary)
        return Response(serializer.data)


class WalletTransactionListView(generics.ListAPIView):
    serializer_class = ser.WalletTransactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["transaction_type"]

    def get_queryset(self):
        return WalletTransaction.objects.filter(wallet__user=self.request.user).order_by("-created_at")


class AdminWalletTransactionListView(generics.ListAPIView):
    """FINANCE/SUPER_ADMIN — wallet visibility is a FINANCE-role concern
    (see apps.core.permissions for the full role→capability mapping).
    """

    serializer_class = ser.AdminWalletTransactionSerializer
    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["transaction_type", "wallet"]
    queryset = WalletTransaction.objects.all().order_by("-created_at")


class AdminAdjustBalanceView(APIView):
    """POST /api/v1/admin/wallet/adjust/ — the only way an admin can move
    a user's balance, and it always goes through WalletService, so it's
    always a properly ledgered, non-negative-balance-respecting operation
    — never a direct field edit.
    """

    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]

    def post(self, request):
        serializer = ser.AdminAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            target_user = User.objects.get(id=serializer.validated_data["user_id"])
        except User.DoesNotExist:
            raise UserNotFoundError()

        txn = WalletService.record_transaction(
            user=target_user,
            transaction_type=TransactionType.ADMIN_ADJUSTMENT,
            amount=serializer.validated_data["amount"],
            description=serializer.validated_data["reason"],
            created_by=request.user,
        )
        AuditService.log(
            actor=request.user,
            action="wallet.adjust",
            target_type="user",
            target_id=target_user.id,
            metadata={"amount": str(serializer.validated_data["amount"]), "reason": serializer.validated_data["reason"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminWalletTransactionSerializer(txn).data, status=status.HTTP_201_CREATED)
