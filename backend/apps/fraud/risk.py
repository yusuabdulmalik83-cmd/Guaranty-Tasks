"""Risk-score-to-band mapping, exactly as specified in the blueprint:
0-30 NORMAL, 31-60 REVIEW, 61-80 RESTRICTED, 81-100 HIGH_RISK.

Kept in its own tiny module — not inline in services.py, not a method on
SecurityEvent — so `apps.users.models.User.risk_level` can import just this
pure function without pulling in the rest of apps.fraud (models, services,
signal receivers). apps.fraud.services already imports User at module
level; this keeps that from ever becoming a real circular import.
"""


def risk_level_for_score(score: int) -> str:
    if score <= 30:
        return "NORMAL"
    if score <= 60:
        return "REVIEW"
    if score <= 80:
        return "RESTRICTED"
    return "HIGH_RISK"
