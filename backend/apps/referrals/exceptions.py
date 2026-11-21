from apps.core.exceptions import DomainError


class SelfReferralError(DomainError):
    default_code = "self_referral_not_allowed"
    default_message = "You cannot refer yourself."
    default_status_code = 400


class ReferralNotFoundError(DomainError):
    default_code = "referral_not_found"
    default_message = "Referral not found."
    default_status_code = 404


class ReferralAlreadyRewardedError(DomainError):
    default_code = "referral_already_rewarded"
    default_message = (
        "This referral has already been rewarded and cannot be blocked retroactively. "
        "Use a wallet admin adjustment to claw back funds if needed."
    )
    default_status_code = 400
