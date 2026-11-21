from apps.core.exceptions import DomainError


class PaymentProcessingError(DomainError):
    default_code = "payment_processing_error"
    default_message = "The withdrawal destination details are invalid."
    default_status_code = 400


class WebhookProcessingError(DomainError):
    default_code = "webhook_processing_error"
    default_message = "Unable to process this webhook."
    default_status_code = 400
