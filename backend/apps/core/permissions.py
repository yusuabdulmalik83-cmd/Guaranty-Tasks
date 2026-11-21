from rest_framework.permissions import BasePermission

from apps.users.models import AdminRole, UserStatus


class IsActiveAccount(BasePermission):
    """Defense-in-depth beyond Phase 2's login-time checks.

    Access tokens are short-lived (15 min) but not instant — this makes
    sure a user suspended *after* a token was issued can't keep acting on
    it until it expires.
    """

    message = "Your account is not active."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.status == UserStatus.ACTIVE
            and user.is_email_verified
        )


class IsAdminUser(BasePermission):
    """Base admin gate: 'is this user an admin of any kind'.

    Phase 8 adds granular role checks (SUPER_ADMIN vs FINANCE vs SUPPORT,
    etc.) on top of this — every admin endpoint already enforces this base
    gate server-side starting now, so Phase 8 only ever narrows access
    further, never has to retrofit a missing check.
    """

    message = "Admin access required."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin)


def require_admin_roles(*roles):
    """Factory for a role-specific admin permission class.

    SUPER_ADMIN is *always* implicitly allowed — it's the "can do
    everything" role, so it would be pointless (and error-prone) to have
    to list it at every call site. Returns a fresh class per call; that's
    fine, DRF permission classes are stateless and instantiated per-request
    regardless of where the class object came from.

    Role → capability mapping used throughout the admin API (Phase 8):
      SUPER_ADMIN — everything.
      ADMIN       — task management, user management (not role
                    assignment), audit log viewing, system settings,
                    dashboard.
      MODERATOR   — submission review, referral blocking, fraud event
                    review/resolution.
      FINANCE     — wallet transactions/adjustments, withdrawal
                    approve/reject/process.
      SUPPORT     — read-only user lookup, dashboard.
    Role assignment itself (granting/revoking admin_role) is SUPER_ADMIN
    only, everywhere — it's the one action with real privilege-escalation
    risk, so it doesn't get delegated to ADMIN the way most general
    administration does.
    """
    allowed = set(roles) | {AdminRole.SUPER_ADMIN}

    class _RoleGate(BasePermission):
        message = f"Requires one of these admin roles: {', '.join(sorted(allowed))}."

        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and user.admin_role in allowed)

    return _RoleGate


IsSuperAdmin = require_admin_roles()
IsAdminRole = require_admin_roles(AdminRole.ADMIN)
IsModeratorRole = require_admin_roles(AdminRole.MODERATOR)
IsFinanceRole = require_admin_roles(AdminRole.FINANCE)
IsSupportOrAdminRole = require_admin_roles(AdminRole.SUPPORT, AdminRole.ADMIN)
