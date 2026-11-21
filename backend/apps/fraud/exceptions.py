from apps.core.exceptions import DomainError


class SecurityEventNotFoundError(DomainError):
    default_code = "security_event_not_found"
    default_message = "Security event not found."
    default_status_code = 404
