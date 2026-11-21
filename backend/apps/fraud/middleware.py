"""Attaches lightweight client metadata (IP, user agent) to every request.

Kept deliberately dumb in Phase 1 — no scoring or persistence yet. Phase 7
adds the Device/LoginAttempt/SecurityEvent models and the risk-scoring
service that consumes `request.client_ip` / `request.client_user_agent`.
"""


def get_client_ip(request) -> str:
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


class ClientMetadataMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.client_ip = get_client_ip(request)
        request.client_user_agent = request.META.get("HTTP_USER_AGENT", "")
        return self.get_response(request)
