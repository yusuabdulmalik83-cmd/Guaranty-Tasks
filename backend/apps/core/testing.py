from apps.users.models import AdminRole, User, UserStatus

PASSWORD = "Str0ng-Passw0rd!"


def make_active_user(email="user@example.com", **extra) -> User:
    user = User.objects.create_user(email=email, password=PASSWORD, full_name="Test User", **extra)
    user.is_email_verified = True
    user.status = UserStatus.ACTIVE
    user.save(update_fields=["is_email_verified", "status"])
    return user


def make_admin_user(email="admin@example.com", role=AdminRole.ADMIN) -> User:
    user = make_active_user(email=email)
    user.admin_role = role
    user.is_staff = True
    user.save(update_fields=["admin_role", "is_staff"])
    return user


def auth_client(client, user):
    from rest_framework_simplejwt.tokens import RefreshToken

    token = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client
