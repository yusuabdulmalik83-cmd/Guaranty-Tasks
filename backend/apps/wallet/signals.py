import django.dispatch

# Fired after every WalletTransaction is successfully recorded — every
# type, not just rewards. Phase 9's notifications app listens and decides
# for itself which transaction types are worth telling the user about
# (task/referral rewards) versus internal bookkeeping the user doesn't
# need a push for (a withdrawal reservation debit, an admin adjustment).
# Wallet itself stays agnostic of what, if anything, happens with this.
transaction_recorded = django.dispatch.Signal()
