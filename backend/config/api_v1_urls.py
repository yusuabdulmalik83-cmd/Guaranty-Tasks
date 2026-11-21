"""
/api/v1/ route aggregator.

Each line is uncommented as the corresponding phase is implemented, per the
blueprint's phased build order. This keeps config.urls stable while apps are
added incrementally.
"""
from django.urls import include, path

urlpatterns = [
    # Phase 2 — Authentication
    path("auth/", include("apps.accounts.urls")),
    path("me/", include("apps.users.urls")),

    # Phase 3 — Tasks & submissions
    path("tasks/", include("apps.tasks.urls")),
    path("submissions/", include("apps.submissions.urls")),
    path("admin/tasks/", include("apps.tasks.admin_urls")),
    path("admin/submissions/", include("apps.submissions.admin_urls")),

    # Phase 4 — Wallet
    path("wallet/", include("apps.wallet.urls")),
    path("admin/wallet/", include("apps.wallet.admin_urls")),

    # Phase 5 — Referrals
    path("referrals/", include("apps.referrals.urls")),
    path("admin/referrals/", include("apps.referrals.admin_urls")),

    # Phase 6 — Withdrawals & payments
    path("withdrawals/", include("apps.withdrawals.urls")),
    path("admin/withdrawals/", include("apps.withdrawals.admin_urls")),
    path("payments/webhooks/", include("apps.payments.urls")),

    # Phase 9 — Notifications
    path("notifications/", include("apps.notifications.urls")),
    path("admin/notifications/", include("apps.notifications.admin_urls")),

    # Phase 7 — Fraud & security (admin-only; no user-facing endpoints)
    path("admin/fraud/", include("apps.fraud.admin_urls")),

    # Phase 8 — Admin / RBAC
    path("admin/dashboard/", include("apps.admin_panel.urls")),
    path("admin/users/", include("apps.users.admin_urls")),
    path("admin/audit-logs/", include("apps.audit.admin_urls")),
    path("admin/settings/", include("apps.core.settings_urls")),
]
