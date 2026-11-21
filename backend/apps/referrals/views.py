from decimal import Decimal

from django.db.models import Sum
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsModeratorRole
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService

from . import serializers as ser
from .models import Referral, ReferralStatus
from .services import ReferralService


class MyReferralSummaryView(APIView):
    """GET /api/v1/referrals/summary/ — the numbers a "refer a friend"
    dashboard card needs: the user's own code, how many people they've
    referred, how many of those paid out, and total referral earnings.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        referrals_qs = Referral.objects.filter(referrer=user)
        wallet = WalletService.get_or_create_wallet(user)
        total_earned = (
            wallet.transactions.filter(transaction_type=TransactionType.REFERRAL_REWARD).aggregate(
                total=Sum("amount")
            )["total"]
            or Decimal("0.00")
        )

        summary = {
            "referral_code": user.referral_code,
            "total_referred": referrals_qs.count(),
            "total_rewarded": referrals_qs.filter(status=ReferralStatus.REWARDED).count(),
            "total_earned": total_earned,
        }
        return Response(ser.ReferralSummarySerializer(summary).data)


class MyReferralListView(generics.ListAPIView):
    serializer_class = ser.ReferralSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Referral.objects.filter(referrer=self.request.user).order_by("-created_at")


class AdminReferralListView(generics.ListAPIView):
    """MODERATOR/SUPER_ADMIN — referral abuse review sits with the same
    role as submission review (see apps.core.permissions for the full
    role→capability mapping).
    """

    serializer_class = ser.AdminReferralSerializer
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "referrer"]
    queryset = Referral.objects.all().order_by("-created_at")


class AdminBlockReferralView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsModeratorRole]

    def post(self, request, referral_id):
        serializer = ser.BlockReferralSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        referral = ReferralService.block(
            referral_id=referral_id, admin_user=request.user, reason=serializer.validated_data["reason"]
        )
        AuditService.log(
            actor=request.user,
            action="referral.block",
            target_type="referral",
            target_id=referral.id,
            metadata={"reason": serializer.validated_data["reason"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminReferralSerializer(referral).data)
