import logging
import uuid

from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("guaranty")


class DomainError(Exception):
    """Base class for expected business-rule violations.

    Raise this (or a subclass) from service-layer code for conditions like
    'insufficient balance' or 'task already completed' — the exception
    handler below turns it into a clean, safe API error response.
    """

    default_code = "domain_error"
    default_message = "The request could not be completed."
    default_status_code = 400

    def __init__(self, message: str | None = None, code: str | None = None, status_code: int | None = None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        self.status_code = status_code or self.default_status_code
        super().__init__(self.message)


def standard_exception_handler(exc, context):
    """Wraps DRF's default handler to produce a consistent error shape and
    to guarantee unexpected exceptions never leak stack traces or internal
    details to the client — they get a generic message and a correlation id
    that can be cross-referenced in server logs.
    """
    if isinstance(exc, DomainError):
        return _error_response(exc.code, exc.message, status_code=exc.status_code)

    response = drf_exception_handler(exc, context)

    if response is not None:
        detail = response.data
        code = getattr(exc, "default_code", "error")
        message = detail.get("detail") if isinstance(detail, dict) and "detail" in detail else detail
        response.data = {
            "error": {
                "code": code,
                "message": message,
            }
        }
        return response

    # Unhandled exception: log with a correlation id, never expose details.
    correlation_id = str(uuid.uuid4())
    logger.exception("Unhandled exception [correlation_id=%s]", correlation_id)
    return _error_response(
        "internal_error",
        "Something went wrong. Please try again.",
        status_code=500,
        correlation_id=correlation_id,
    )


def _error_response(code, message, status_code, correlation_id=None):
    from rest_framework.response import Response

    payload = {"error": {"code": code, "message": message}}
    if correlation_id:
        payload["error"]["correlation_id"] = correlation_id
    return Response(payload, status=status_code)
