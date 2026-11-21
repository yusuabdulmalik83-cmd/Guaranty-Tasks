from apps.core.exceptions import DomainError


class BelowMinimumWithdrawalError(DomainError):
    default_code = "below_minimum_withdrawal"
    default_message = "This amount is below the minimum withdrawal."
    default_status_code = 400


class WithdrawalNotFoundError(DomainError):
    default_code = "withdrawal_not_found"
    default_message = "Withdrawal not found."
    default_status_code = 404


class WithdrawalNotPendingError(DomainError):
    default_code = "withdrawal_not_pending"
    default_message = "This withdrawal is not awaiting approval."
    default_status_code = 400


class WithdrawalNotRejectableError(DomainError):
    default_code = "withdrawal_not_rejectable"
    default_message = "This withdrawal can no longer be rejected."
    default_status_code = 400


class WithdrawalNotCancellableError(DomainError):
    default_code = "withdrawal_not_cancellable"
    default_message = "This withdrawal can no longer be cancelled — it has already been reviewed."
    default_status_code = 400


class WithdrawalNotApprovedError(DomainError):
    default_code = "withdrawal_not_approved"
    default_message = "This withdrawal must be approved before it can be processed."
    default_status_code = 400
