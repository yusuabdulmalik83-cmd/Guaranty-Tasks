"""Shared cryptographic helpers.

Kept in `core` so every app hashes secrets (OTPs, reset tokens, etc.)
the same way, rather than each app re-implementing it slightly differently.
"""
import hashlib
import hmac
import secrets

from django.conf import settings


def generate_numeric_code(length: int = 6) -> str:
    """Cryptographically-secure numeric code (e.g. an OTP)."""
    return "".join(secrets.choice("0123456789") for _ in range(length))


def hash_secret(value: str) -> str:
    """One-way hash for short-lived secrets (OTPs, reset codes).

    Uses HMAC-SHA256 keyed with SECRET_KEY so the stored hash can't be
    reversed or looked up even if the database leaks, and can't be
    recomputed by anyone without the app's secret key.
    """
    return hmac.new(
        settings.SECRET_KEY.encode(),
        value.encode(),
        hashlib.sha256,
    ).hexdigest()


def constant_time_compare(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)
