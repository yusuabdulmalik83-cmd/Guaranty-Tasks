import pytest
from django.db import IntegrityError, transaction

from apps.users.models import AdminRole, User, UserStatus


@pytest.mark.django_db
def test_create_user_defaults():
    user = User.objects.create_user(email="jane@example.com", password="a-strong-pass-1", full_name="Jane Doe")

    assert user.email == "jane@example.com"
    assert user.check_password("a-strong-pass-1")
    assert user.status == UserStatus.PENDING_VERIFICATION
    assert user.is_email_verified is False
    assert user.is_admin is False
    assert len(user.referral_code) == 8


@pytest.mark.django_db
def test_email_is_unique():
    User.objects.create_user(email="dup@example.com", password="a-strong-pass-1", full_name="A")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.create_user(email="dup@example.com", password="a-strong-pass-2", full_name="B")


@pytest.mark.django_db
def test_referral_relationship():
    referrer = User.objects.create_user(email="ref@example.com", password="a-strong-pass-1", full_name="Referrer")
    referred = User.objects.create_user(
        email="referred@example.com",
        password="a-strong-pass-1",
        full_name="Referred",
        referred_by=referrer,
    )
    assert referred.referred_by_id == referrer.id
    assert referrer.referrals.count() == 1


@pytest.mark.django_db
def test_user_cannot_refer_self_constraint():
    user = User.objects.create_user(email="self@example.com", password="a-strong-pass-1", full_name="Self")
    user.referred_by_id = user.id
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            user.save(update_fields=["referred_by"])


@pytest.mark.django_db
def test_create_superuser_sets_admin_role():
    admin = User.objects.create_superuser(email="admin@example.com", password="a-strong-pass-1", full_name="Admin")
    assert admin.is_staff is True
    assert admin.is_superuser is True
    assert admin.admin_role == AdminRole.SUPER_ADMIN
    assert admin.is_admin is True
