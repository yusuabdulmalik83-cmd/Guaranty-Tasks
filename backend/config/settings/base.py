"""
Base settings for Guaranty Tasks.

Environment-specific settings (dev.py / prod.py) import * from this module
and override/extend as needed. Nothing here should contain real secrets —
all sensitive values come from environment variables (see .env.example).
"""
import os
from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
)

# Read .env if present (local/dev only — never committed to git)
env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(str(env_file))

SECRET_KEY = env("DJANGO_SECRET_KEY", default="unsafe-dev-key-do-not-use-in-production")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:5173")
API_URL = env("API_URL", default="http://localhost:8000")

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "corsheaders",
    "django_celery_beat",
    "django_celery_results",
]

LOCAL_APPS = [
    "apps.core",
    "apps.users",
    "apps.accounts",
    "apps.tasks",
    "apps.submissions",
    "apps.wallet",
    "apps.referrals",
    "apps.withdrawals",
    "apps.payments",
    "apps.fraud",
    "apps.notifications",
    "apps.admin_panel",
    "apps.audit",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

AUTH_USER_MODEL = "users.User"

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.audit.middleware.RequestAuditMiddleware",
    "apps.fraud.middleware.ClientMetadataMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database (PostgreSQL — mandatory, no SQLite fallback in real environments)
# ---------------------------------------------------------------------------
DATABASES = {
    "default": env.db_url(
        "DATABASE_URL",
        default="postgres://guaranty:guaranty@localhost:5432/guaranty_tasks",
    )
}
DATABASES["default"]["ATOMIC_REQUESTS"] = False  # we use explicit transaction.atomic() around financial ops
DATABASES["default"]["CONN_MAX_AGE"] = 60

# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# I18N
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static / media
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# DRF
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardResultsPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.ScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "auth": "10/min",
        "otp": "20/min",
        "otp-resend": "3/min",
        "withdrawals": "10/min",
        "submissions": "30/min",
        "password-reset": "5/min",
    },
    "EXCEPTION_HANDLER": "apps.core.exceptions.standard_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "rest_framework.schemas.coreapi.AutoSchema",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

# ---------------------------------------------------------------------------
# JWT (djangorestframework-simplejwt)
# ---------------------------------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": env("JWT_SECRET", default=SECRET_KEY),
    "VERIFYING_KEY": None,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# A second, separate secret is intentionally supported for refresh-token
# signing isolation if REFRESH-specific rotation is later split into its
# own token backend. Currently simplejwt signs both with SIGNING_KEY above;
# JWT_REFRESH_SECRET is reserved/validated here so it's documented and can
# be wired in without a settings-shape change later.
JWT_REFRESH_SECRET = env("JWT_REFRESH_SECRET", default=None)

# ---------------------------------------------------------------------------
# CORS / CSRF
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[FRONTEND_URL])
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[FRONTEND_URL])

# ---------------------------------------------------------------------------
# Redis / Celery
# ---------------------------------------------------------------------------
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = "django-db"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=False)

# ---------------------------------------------------------------------------
# Email - SMTP Configuration
# ---------------------------------------------------------------------------
EMAIL_BACKEND = env(
    "DJANGO_EMAIL_BACKEND",
    default="django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = env("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_TIMEOUT = env.int("EMAIL_TIMEOUT", default=20)

EMAIL_API_KEY = env("EMAIL_API_KEY", default=None)
DEFAULT_FROM_EMAIL = env(
    "EMAIL_FROM",
    default=EMAIL_HOST_USER or "noreply@guarantytasks.local",
)

# ---------------------------------------------------------------------------
# Storage (S3-compatible, via django-storages) — configured but not forced on
# in dev; MEDIA falls back to local filesystem unless USE_S3=True.
# ---------------------------------------------------------------------------
USE_S3 = env.bool("USE_S3", default=False)
if USE_S3:
    STORAGES = {
        "default": {"BACKEND": "storages.backends.s3boto3.S3Boto3Storage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    AWS_ACCESS_KEY_ID = env("STORAGE_ACCESS_KEY_ID", default=None)
    AWS_SECRET_ACCESS_KEY = env("STORAGE_SECRET_ACCESS_KEY", default=None)
    AWS_STORAGE_BUCKET_NAME = env("STORAGE_BUCKET_NAME", default=None)
    AWS_S3_ENDPOINT_URL = env("STORAGE_ENDPOINT_URL", default=None)
    AWS_S3_REGION_NAME = env("STORAGE_REGION", default=None)
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = True
    AWS_S3_SIGNATURE_VERSION = "s3v4"

# ---------------------------------------------------------------------------
# Payments (provider abstraction; actual provider selected via env var)
# ---------------------------------------------------------------------------
PAYMENT_PROVIDER = env("PAYMENT_PROVIDER", default="development")  # 'development' | 'stripe' | 'flutterwave' | ...
PAYMENT_API_KEY = env("PAYMENT_API_KEY", default=None)
PAYMENT_WEBHOOK_SECRET = env("PAYMENT_WEBHOOK_SECRET", default=None)

# ---------------------------------------------------------------------------
# IP intelligence (optional)
# ---------------------------------------------------------------------------
IP_INTEL_PROVIDER = env("IP_INTEL_PROVIDER", default=None)
IP_INTEL_API_KEY = env("IP_INTEL_API_KEY", default=None)

# ---------------------------------------------------------------------------
# Business constants (referenced from services, never hard-coded inline)
# ---------------------------------------------------------------------------
REFERRAL_REWARD_AMOUNT = "0.50"
WITHDRAWAL_MINIMUM_AMOUNT = "10.00"
OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 60

PASSWORD_RESET_CODE_LENGTH = 6
PASSWORD_RESET_EXPIRY_MINUTES = 15
PASSWORD_RESET_MAX_ATTEMPTS = 5

# --- Fraud detection thresholds (Phase 7) ---
# Risk-score bands themselves (0-30 NORMAL / 31-60 REVIEW / 61-80
# RESTRICTED / 81-100 HIGH_RISK) are exact numbers from the blueprint and
# are hardcoded in apps.fraud.risk rather than configurable here — these
# velocity thresholds, by contrast, are genuinely environment-dependent
# tuning knobs.
FRAUD_LOGIN_FAILURE_THRESHOLD = 5
FRAUD_LOGIN_FAILURE_WINDOW_MINUTES = 15
FRAUD_REGISTRATION_VELOCITY_THRESHOLD = 3
FRAUD_REGISTRATION_VELOCITY_WINDOW_MINUTES = 60
FRAUD_SUBMISSION_VELOCITY_THRESHOLD = 10
FRAUD_SUBMISSION_VELOCITY_WINDOW_MINUTES = 10
FRAUD_WITHDRAWAL_VELOCITY_THRESHOLD = 3
FRAUD_WITHDRAWAL_VELOCITY_WINDOW_HOURS = 24
FRAUD_REFERRAL_VELOCITY_THRESHOLD = 5
FRAUD_REFERRAL_VELOCITY_WINDOW_HOURS = 24

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "guaranty": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

# Never log sensitive fields even accidentally via request logging middleware.
SENSITIVE_FIELDS = {
    "password",
    "password2",
    "confirm_password",
    "otp",
    "otp_code",
    "token",
    "refresh",
    "access",
    "jwt",
    "secret",
    "authorization",
}
