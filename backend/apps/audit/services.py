import logging

from .models import AuditLog

logger = logging.getLogger("guaranty")


class AuditService:
    """Called explicitly from each admin action view, right after the
    underlying service call succeeds — not via middleware. Middleware-based
    automatic capture was considered and rejected for this phase: it would
    need to generically infer "what happened" from a request/response pair
    for every mutating endpoint, which produces vague, hard-to-query log
    entries ("PATCH /api/v1/admin/tasks/<id>/ succeeded") compared to an
    explicit call site that knows exactly what happened
    ("task.update", target_type="task", metadata={"status": "ACTIVE"}).
    `apps.audit.middleware.RequestAuditMiddleware` (Phase 1) stays a no-op
    placeholder — explicit logging is the actual mechanism.

    One known tradeoff: this call happens *after* the action's own atomic
    transaction has already committed, not inside the same transaction —
    so it's possible (if rare — a DB write failing immediately after a
    prior one succeeded) for an action to succeed without being logged.
    The reverse (a logged action that didn't actually happen) can't occur.
    A stronger guarantee would thread AuditService.log calls into each
    service method's own atomic block; left as a future refinement rather
    than done here, to keep this phase's per-endpoint touch mechanical and
    reviewable.
    """

    @staticmethod
    def log(
        *,
        actor,
        action: str,
        target_type: str = "",
        target_id: str = "",
        metadata: dict | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        entry = AuditLog.objects.create(
            actor=actor,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id else "",
            metadata=metadata or {},
            ip_address=ip_address or None,
        )
        logger.info(
            "Audit log recorded [actor_id=%s, action=%s, target=%s:%s]",
            getattr(actor, "id", None),
            action,
            target_type,
            target_id,
        )
        return entry
