from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.permissions import IsActiveAccount, IsFinanceRole

from . import serializers as ser
from .models import Withdrawal
from .services import WithdrawalService


class RequestWithdrawalView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsActiveAccount]
    throttle_scope = "withdrawals"

    def post(self, request):
        serializer = ser.RequestWithdrawalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        withdrawal = WithdrawalService.request_withdrawal(
            user=request.user,
            amount=serializer.validated_data["amount"],
            destination_type=serializer.validated_data["destination_type"],
            destination_details=serializer.validated_data["destination_details"],
        )
        return Response(ser.WithdrawalSerializer(withdrawal).data, status=status.HTTP_201_CREATED)


class MyWithdrawalListView(generics.ListAPIView):
    serializer_class = ser.WithdrawalSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status"]

    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user).order_by("-created_at")


class MyWithdrawalDetailView(generics.RetrieveAPIView):
    serializer_class = ser.WithdrawalSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user)


class CancelWithdrawalView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, withdrawal_id):
        withdrawal = WithdrawalService.cancel(withdrawal_id=withdrawal_id, user=request.user)
        return Response(ser.WithdrawalSerializer(withdrawal).data)


class AdminWithdrawalListView(generics.ListAPIView):
    """FINANCE/SUPER_ADMIN — withdrawal review is the FINANCE role's core
    responsibility (see apps.core.permissions for the full
    role→capability mapping).
    """

    serializer_class = ser.AdminWithdrawalSerializer
    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "user"]
    queryset = Withdrawal.objects.all().order_by("-created_at")


class AdminWithdrawalDetailView(generics.RetrieveAPIView):
    serializer_class = ser.AdminWithdrawalSerializer
    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]
    queryset = Withdrawal.objects.all()


class AdminApproveWithdrawalView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]

    def post(self, request, withdrawal_id):
        withdrawal = WithdrawalService.approve(withdrawal_id=withdrawal_id, admin_user=request.user)
        AuditService.log(
            actor=request.user,
            action="withdrawal.approve",
            target_type="withdrawal",
            target_id=withdrawal.id,
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminWithdrawalSerializer(withdrawal).data)


class AdminRejectWithdrawalView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]

    def post(self, request, withdrawal_id):
        serializer = ser.RejectWithdrawalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        withdrawal = WithdrawalService.reject(
            withdrawal_id=withdrawal_id, admin_user=request.user, reason=serializer.validated_data["reason"]
        )
        AuditService.log(
            actor=request.user,
            action="withdrawal.reject",
            target_type="withdrawal",
            target_id=withdrawal.id,
            metadata={"reason": serializer.validated_data["reason"]},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminWithdrawalSerializer(withdrawal).data)


class AdminProcessWithdrawalView(APIView):
    """POST /api/v1/admin/withdrawals/{id}/process/ — attempts the actual
    payout via PaymentService. With the development adapter this resolves
    to PAID synchronously; with a real async provider it may stay
    PROCESSING until a webhook confirms it (see apps.payments.views).
    """

    permission_classes = [permissions.IsAuthenticated, IsFinanceRole]

    def post(self, request, withdrawal_id):
        withdrawal = WithdrawalService.process(withdrawal_id=withdrawal_id, admin_user=request.user)
        AuditService.log(
            actor=request.user,
            action="withdrawal.process",
            target_type="withdrawal",
            target_id=withdrawal.id,
            metadata={"resulting_status": withdrawal.status},
            ip_address=getattr(request, "client_ip", None),
        )
        return Response(ser.AdminWithdrawalSerializer(withdrawal).data)
