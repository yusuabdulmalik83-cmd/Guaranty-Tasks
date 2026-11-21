import django.dispatch

# Fired when a user starts a task (before any proof is submitted). Phase 7's
# fraud app listens for this to detect abnormally high task-start velocity;
# submissions doesn't know or care whether anything is listening.
submission_started = django.dispatch.Signal()

# Fired when an admin approves a submission. Phase 4's wallet app connects a
# receiver here to create the reward ledger transaction. Submissions never
# imports or touches the wallet directly — the blueprint calls for external
# integrations (and, by the same logic, other domains' side effects) to sit
# behind clean interfaces rather than being reached into directly. The
# receiver is responsible for its own atomicity and idempotency guard
# against firing twice for the same submission.
submission_approved = django.dispatch.Signal()

# Fired when an admin rejects a submission. Phase 9's notifications app
# listens for this to tell the user; nothing else currently depends on it.
submission_rejected = django.dispatch.Signal()
