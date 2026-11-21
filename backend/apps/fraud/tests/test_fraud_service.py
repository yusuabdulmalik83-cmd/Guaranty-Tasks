import pytest

from apps.core.testing import make_active_user, make_admin_user
from apps.fraud.exceptions import SecurityEventNotFoundError
from apps.fraud.models import SecurityEvent, SecurityEventType
from apps.fraud.risk import risk_level_for_score
from apps.fraud.services import FraudService


@pytest.mark.parametrize(
    "score,expected",
    [(0, "NORMAL"), (30, "NORMAL"), (31, "REVIEW"), (60, "REVIEW"), (61, "RESTRICTED"), (80, "RESTRICTED"), (81, "HIGH_RISK"), (100, "HIGH_RISK")],
)
def test_risk_level_bands_match_blueprint_exactly(score, expected):
    assert risk_level_for_score(score) == expected


@pytest.mark.django_db
def test_record_event_increases_risk_score_and_is_clamped_at_100():
    user = make_active_user()
    FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=60, description="a")
    user.refresh_from_db()
    assert user.risk_score == 60
    assert user.risk_level == "REVIEW"

    FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=60, description="b")
    user.refresh_from_db()
    assert user.risk_score == 100  # clamped, not 120
    assert user.risk_level == "HIGH_RISK"


@pytest.mark.django_db
def test_record_event_with_no_user_does_not_error():
    event = FraudService.record_event(user=None, event_type=SecurityEventType.OTHER, points=10, description="anon")
    assert event.user is None


@pytest.mark.django_db
def test_resolve_event_decrements_risk_score_and_marks_resolved():
    user = make_active_user()
    admin = make_admin_user()
    event = FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=25, description="x")
    user.refresh_from_db()
    assert user.risk_score == 25

    resolved = FraudService.resolve_event(event_id=event.id, admin_user=admin, notes="False positive")
    user.refresh_from_db()

    assert resolved.resolved is True
    assert resolved.resolved_by_id == admin.id
    assert resolved.resolution_notes == "False positive"
    assert user.risk_score == 0


@pytest.mark.django_db
def test_resolving_an_already_resolved_event_is_a_no_op():
    user = make_active_user()
    admin = make_admin_user()
    event = FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=15, description="x")
    FraudService.resolve_event(event_id=event.id, admin_user=admin, notes="first")
    user.refresh_from_db()
    assert user.risk_score == 0

    FraudService.resolve_event(event_id=event.id, admin_user=admin, notes="second")
    user.refresh_from_db()
    assert user.risk_score == 0  # not decremented twice


@pytest.mark.django_db
def test_resolve_nonexistent_event_raises():
    admin = make_admin_user()
    import uuid

    with pytest.raises(SecurityEventNotFoundError):
        FraudService.resolve_event(event_id=uuid.uuid4(), admin_user=admin)


@pytest.mark.django_db
def test_risk_score_never_goes_negative_from_resolution():
    user = make_active_user()
    admin = make_admin_user()
    # Manually award a small amount, then resolve — score floors at 0
    # rather than going negative even if points_awarded exceeds current score.
    event = FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=5, description="x")
    user.risk_score = 2
    user.save(update_fields=["risk_score"])

    FraudService.resolve_event(event_id=event.id, admin_user=admin)
    user.refresh_from_db()
    assert user.risk_score == 0
