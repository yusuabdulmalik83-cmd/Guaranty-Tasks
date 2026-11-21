from apps.core.exceptions import DomainError


class InvalidReferralCodeError(DomainError):
    default_code = "invalid_referral_code"
    default_message = "The referral code provided is not valid."
    default_status_code = 400


class AccountAlreadyVerifiedError(DomainError):
    default_code = "account_already_verified"
    default_message = "This account's email is already verified."
    default_status_code = 400


class InvalidOTPError(DomainError):
    default_code = "invalid_otp"
    default_message = "The verification code is incorrect."
    default_status_code = 400


class ExpiredOTPError(DomainError):
    default_code = "otp_expired"
    default_message = "This verification code has expired. Please request a new one."
    default_status_code = 400


class OTPAttemptsExceededError(DomainError):
    default_code = "otp_attempts_exceeded"
    default_message = "Too many incorrect attempts. Please request a new code."
    default_status_code = 429


class ResendCooldownError(DomainError):
    default_code = "otp_resend_cooldown"
    default_message = "Please wait before requesting another code."
    default_status_code = 429


class InvalidCredentialsError(DomainError):
    default_code = "invalid_credentials"
    default_message = "Incorrect email or password."
    default_status_code = 401


class AccountSuspendedError(DomainError):
    default_code = "account_suspended"
    default_message = "This account has been suspended. Please contact support."
    default_status_code = 403


class AccountNotVerifiedError(DomainError):
    default_code = "account_not_verified"
    default_message = "Please verify your email before logging in."
    default_status_code = 403


class InvalidResetCodeError(DomainError):
    default_code = "invalid_reset_code"
    default_message = "The reset code is incorrect."
    default_status_code = 400


class ResetCodeExpiredError(DomainError):
    default_code = "reset_code_expired"
    default_message = "This reset code has expired. Please request a new one."
    default_status_code = 400


class ResetAttemptsExceededError(DomainError):
    default_code = "reset_attempts_exceeded"
    default_message = "Too many incorrect attempts. Please request a new code."
    default_status_code = 429
