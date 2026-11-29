from apps.core.exceptions import DomainError


class TaskNotAvailableError(DomainError):
    default_code = "task_not_available"
    default_message = "This task is not currently available."
    default_status_code = 400


class SubmissionAlreadyExistsError(DomainError):
    default_code = "submission_already_exists"
    default_message = "You have already started or completed this task."
    default_status_code = 400


class MaxCompletionsReachedError(DomainError):
    default_code = "task_max_completions_reached"
    default_message = "This task has reached its maximum number of completions."
    default_status_code = 409


class DailyLimitReachedError(DomainError):
    default_code = "task_daily_limit_reached"
    default_message = "This task's daily completion limit has been reached. Try again tomorrow."
    default_status_code = 409


class SubmissionNotFoundError(DomainError):
    default_code = "submission_not_found"
    default_message = "Submission not found."
    default_status_code = 404


class ProofAlreadySubmittedError(DomainError):
    default_code = "proof_already_submitted"
    default_message = "Proof has already been submitted for this task."
    default_status_code = 400


class ProofRequiredError(DomainError):
    default_code = "proof_required"
    default_message = "This task requires proof — please provide a screenshot, URL, reference ID, or note."
    default_status_code = 400


class SubmissionNotPendingError(DomainError):
    default_code = "submission_not_pending"
    default_message = "This submission is not awaiting review."
    default_status_code = 400

class ProofNotAllowedForInstantCompletionError(DomainError):
    default_code = "proof_required"
    default_message = "This task requires proof and cannot be completed instantly."
    default_status_code = 400
