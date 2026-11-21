from apps.core.exceptions import DomainError


class UserNotFoundError(DomainError):
    default_code = "user_not_found"
    default_message = "User not found."
    default_status_code = 404


class UserAdminActionNotAllowedError(DomainError):
    default_code = "user_admin_action_not_allowed"
    default_message = "This action cannot be performed on this account."
    default_status_code = 400
