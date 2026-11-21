"""Request-level audit hook.

Phase 1 keeps this a no-op passthrough so the middleware chain and settings
are wired correctly from the start. Phase 8/14 fills this in to persist
AuditLog entries for state-changing admin requests, using the
SENSITIVE_FIELDS setting to redact anything that must never be logged.
"""


class RequestAuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)
