from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import PaymentService


class PaymentWebhookView(APIView):
    """POST /api/v1/payments/webhooks/ — provider-agnostic. A real
    deployment points its payment provider's webhook URL here;
    PaymentService.handle_webhook delegates signature verification to
    whichever adapter is configured, so this view never needs to know
    which provider is in use or how its signatures work.

    Not authenticated via JWT — a payment provider can't obtain one. Trust
    comes entirely from the adapter verifying the webhook's signature.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        signature = request.headers.get("X-Webhook-Signature", "")
        PaymentService.handle_webhook(payload=request.body, signature=signature)
        return Response({"received": True})
