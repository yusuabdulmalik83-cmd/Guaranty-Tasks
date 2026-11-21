import django.dispatch

# Fired after a withdrawal request is successfully created and its funds
# reserved. Phase 7's fraud app listens for this to detect abnormal
# withdrawal-request velocity; withdrawals doesn't know or care whether
# anything is listening.
withdrawal_requested = django.dispatch.Signal()

# Fired when an admin approves or rejects a withdrawal. Phase 9's
# notifications app listens for these to tell the user; nothing else
# currently depends on them.
withdrawal_approved = django.dispatch.Signal()
withdrawal_rejected = django.dispatch.Signal()
