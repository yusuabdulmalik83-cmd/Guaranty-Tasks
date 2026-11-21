from apps.core.exceptions import DomainError


class InsufficientBalanceError(DomainError):
    default_code = "insufficient_balance"
    default_message = "This operation would result in a negative wallet balance."
    default_status_code = 400


class UserNotFoundError(DomainError):
    default_code = "user_not_found"
    default_message = "User not found."
    default_status_code = 404
