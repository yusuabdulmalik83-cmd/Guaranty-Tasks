from .base import *  # noqa: F401,F403

DEBUG = False

if SECRET_KEY == "unsafe-dev-key-do-not-use-in-production":  # noqa: F405
    raise RuntimeError(
        "DJANGO_SECRET_KEY must be set via environment variable in production."
    )

if not ALLOWED_HOSTS or ALLOWED_HOSTS == ["localhost", "127.0.0.1"]:  # noqa: F405
    raise RuntimeError(
        "DJANGO_ALLOWED_HOSTS must be explicitly configured in production."
    )

# --- Transport security ---
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Cookies ---
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False  # Django needs JS to read CSRF token for header injection
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# --- Headers ---
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# --- Request size limits (upload protection) ---
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5MB non-file POST data
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# Production should always be backed by S3-compatible storage for proof uploads.
if not USE_S3:  # noqa: F405
    raise RuntimeError("USE_S3 must be enabled in production (local disk storage is not durable).")

# --- Payment provider guard ---
# The only payment adapter that exists (Phase 6) is DevelopmentPaymentAdapter,
# which fakes every payout and never talks to a real payment rail. Running it
# under DEBUG=False would mean production withdrawals silently "succeed"
# without any money actually moving — refuse to start rather than allow that.
# This check is removed automatically once a real adapter is registered in
# apps.payments.adapters.get_payment_adapter() and PAYMENT_PROVIDER points at it.
if PAYMENT_PROVIDER == "development":  # noqa: F405
    raise RuntimeError(
        "PAYMENT_PROVIDER=development cannot be used in production — it never moves real "
        "money and would silently fake every withdrawal payout. Implement and register a "
        "real BasePaymentAdapter subclass in apps.payments.adapters before deploying."
    )

# --- Email provider guard ---
# The console backend just prints emails to stdout — fine for local dev,
# useless (and a sign of misconfiguration) in production.
if EMAIL_BACKEND == "django.core.mail.backends.console.EmailBackend":  # noqa: F405
    raise RuntimeError(
        "DJANGO_EMAIL_BACKEND is still the console backend — configure a real email "
        "provider (SES, SendGrid, Postmark, etc.) via environment variables before deploying."
    )

# --- Static files ---
# Served directly by gunicorn via whitenoise rather than requiring a
# separate nginx (or CDN) hop just for Django admin/DRF browsable-API
# assets — the frontend SPA itself is still served by its own container
# (see frontend/Dockerfile.prod), this only covers Django's own static files.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
] + MIDDLEWARE[1:]  # noqa: F405
STORAGES["staticfiles"] = {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"}  # noqa: F405

# --- Structured logging ---
# Swaps the human-readable console formatter for single-line JSON, which
# is what most log aggregators (CloudWatch, Datadog, Loki, ...) actually
# want to ingest. Kept as a small stdlib-only formatter (apps.core.logging)
# rather than adding a dependency like python-json-logger for one class.
LOGGING["formatters"]["json"] = {"()": "apps.core.logging.JSONFormatter"}  # noqa: F405
LOGGING["handlers"]["console"]["formatter"] = "json"  # noqa: F405
LOGGING["root"]["level"] = "WARNING"  # noqa: F405
LOGGING["loggers"]["django"]["level"] = "WARNING"  # noqa: F405
LOGGING["loggers"]["guaranty"]["level"] = "INFO"  # noqa: F405
