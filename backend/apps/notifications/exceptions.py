from apps.core.exceptions import DomainError


class NotificationNotFoundError(DomainError):
    default_code = "notification_not_found"
    default_message = "Notification not found."
    default_status_code = 404
