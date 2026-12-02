import json
import logging
import uuid

from django.conf import settings

logger = logging.getLogger("guaranty")


class PaymentAdapterError(Exception):
    """Raised for any provider-level failure (bad destination, rejected
    payout, etc). Caught and translated into a safe, generic domain error
    by PaymentService — callers never see raw provider error text.
    """


class WebhookVerificationError(PaymentAdapterError):
    """Raised specifically when a webhook's signature doesn't verify."""


class BasePaymentAdapter:
    """Every payment provider integration implements this interface.
    Withdrawal/payment code depends only on this interface — never on a
    specific provider's SDK — so swapping or adding a provider means
    writing one new adapter class and pointing PAYMENT_PROVIDER at it,
    with no changes anywhere else in the codebase.
    """

    def validate_destination(self, destination_type: str, details: dict) -> None:
        """Raise PaymentAdapterError if `details` isn't a valid, complete
        destination for `destination_type` (e.g. missing a required field).
        """
        raise NotImplementedError

    def process_payment(self, withdrawal) -> dict:
        """Attempt to actually pay out. Returns
        {"success": bool, "provider_transaction_id": str | None, "error": str | None}.
        For providers that confirm asynchronously, this may return
        success=False with no error (still pending) — the final
        confirmation then arrives via `verify_webhook`.
        """
        raise NotImplementedError

    def check_payment_status(self, provider_transaction_id: str) -> dict:
        """Returns {"status": "paid" | "pending" | "failed", ...}."""
        raise NotImplementedError

    def verify_webhook(self, payload: bytes, signature: str) -> dict:
        """Verify the webhook signature and return a normalized event:
        {"provider_transaction_id": str, "status": "paid" | "failed", "raw": dict}.
        Must raise WebhookVerificationError if the signature doesn't check out.
        """
        raise NotImplementedError


ALLOWED_DESTINATION_TYPES = {"PAYPAL", "BANK_TRANSFER", "MOBILE_MONEY"}


class DevelopmentPaymentAdapter(BasePaymentAdapter):
    """DEVELOPMENT-ONLY. No real payment rail is contacted — every payout
    "succeeds" immediately with a synthetic `DEV-...` reference so the
    withdrawal workflow can be built and tested end-to-end without a real
    provider account. This must never run in a production environment;
    `config/settings/prod.py` doesn't forbid it directly (PAYMENT_PROVIDER
    isn't validated there the way `USE_S3` is), so operationally: don't set
    PAYMENT_PROVIDER=development outside of local dev/CI.

    Wiring a real provider means writing a new BasePaymentAdapter subclass
    (e.g. `StripeConnectPayoutAdapter`, `FlutterwaveAdapter`) that calls the
    provider's real API and verifies its real webhook signature scheme, and
    registering it in `get_payment_adapter()` below. None exists yet.
    """

    def validate_destination(self, destination_type: str, details: dict) -> None:
        if destination_type not in ALLOWED_DESTINATION_TYPES:
            raise PaymentAdapterError(f"Unsupported destination type: {destination_type}")

        if destination_type == "PAYPAL" and not details.get("paypal_email"):
            raise PaymentAdapterError("paypal_email is required for PAYPAL destinations.")
        if destination_type == "BANK_TRANSFER" and not (
            details.get("account_number") and details.get("bank_code")
        ):
            raise PaymentAdapterError("account_number and bank_code are required for BANK_TRANSFER destinations.")
        if destination_type == "MOBILE_MONEY" and not details.get("phone_number"):
            raise PaymentAdapterError("phone_number is required for MOBILE_MONEY destinations.")

    def process_payment(self, withdrawal) -> dict:
        logger.warning(
            "DEVELOPMENT PAYMENT ADAPTER: simulating payout for withdrawal %s — "
            "no real money is moving. Never use this adapter in production.",
            withdrawal.id,
        )
        provider_transaction_id = f"DEV-{uuid.uuid4().hex[:12]}"
        return {"success": True, "provider_transaction_id": provider_transaction_id, "error": None}

    def check_payment_status(self, provider_transaction_id: str) -> dict:
        return {"status": "paid", "provider_transaction_id": provider_transaction_id}

    def verify_webhook(self, payload: bytes, signature: str) -> dict:
        # No real signature scheme exists in dev mode because there's no
        # real shared webhook secret to check against — this intentionally
        # does NOT validate `signature`. A production adapter MUST verify
        # an HMAC (or provider-specific) signature here before trusting
        # anything in the payload; skipping that is the single most
        # dangerous mistake a real adapter could make (arbitrary "you got
        # paid" webhooks from the internet).
        try:
            data = json.loads(payload)
        except (json.JSONDecodeError, TypeError) as exc:
            raise WebhookVerificationError("Malformed webhook payload.") from exc

        return {
            "provider_transaction_id": data.get("provider_transaction_id"),
            "status": data.get("status", "paid"),
            "raw": data,
        }



class DisabledPaymentAdapter(BasePaymentAdapter):
    """Production-safe adapter while real Trust Wallet payouts are unavailable."""

    def validate_destination(self, destination_type: str, details: dict) -> None:
        raise PaymentAdapterError("Withdrawals are temporarily unavailable.")

    def process_payment(self, withdrawal) -> dict:
        raise PaymentAdapterError("Payout processing is disabled until Trust Wallet is integrated.")

    def check_payment_status(self, provider_transaction_id: str) -> dict:
        raise PaymentAdapterError("Payment status checks are disabled.")

    def verify_webhook(self, payload: bytes, signature: str) -> dict:
        raise WebhookVerificationError("Payment webhooks are disabled.")

def get_payment_adapter() -> BasePaymentAdapter:
    provider = settings.PAYMENT_PROVIDER
    if provider == "development":
        return DevelopmentPaymentAdapter()
    if provider == "disabled":
        return DisabledPaymentAdapter()

    # Real providers go here as their own adapter classes. Raising clearly
    # is preferable to two worse options: silently falling back to the
    # development adapter (which would fake success in what's supposed to
    # be a real environment) or inventing a fake integration that pretends
    # to talk to a provider it doesn't actually have credentials for.
    raise NotImplementedError(
        f"No payment adapter implemented for PAYMENT_PROVIDER={provider!r}. "
        "Implement a BasePaymentAdapter subclass for this provider and register "
        "it in apps.payments.adapters.get_payment_adapter()."
    )
