import redis
from django.conf import settings
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def _check_database() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return True
    except Exception:
        return False


def _check_redis() -> bool:
    try:
        client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        return bool(client.ping())
    except Exception:
        return False


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """GET /health/ — used by load balancers / uptime monitors.

    Checks both the database and Redis (Celery's broker) are reachable —
    "healthy" should mean the app can actually do its job end to end
    (serve requests *and* enqueue background work like OTP/notification
    emails), not just that the database happens to be up while Celery is
    silently unable to process anything.
    """
    checks = {"database": _check_database(), "redis": _check_redis()}
    all_ok = all(checks.values())

    return Response(
        {"status": "healthy" if all_ok else "unhealthy", **checks},
        status=200 if all_ok else 503,
    )
