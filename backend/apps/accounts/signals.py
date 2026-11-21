import django.dispatch

# Fired after a new user successfully registers with a *valid* referral
# code (i.e. `referrer` is never None here). Accounts already attaches
# `referred_by` on the User itself at registration time — this signal is
# purely so apps.referrals can create its own Referral tracking record
# without apps.accounts importing or knowing anything about referrals.
user_referred = django.dispatch.Signal()

# Fired after *every* successful registration (referred or not), carrying
# the request context fraud detection needs (Phase 7). Deliberately
# separate from `user_referred` above, which only fires for referred
# registrations and carries a different payload for a different purpose.
user_registered = django.dispatch.Signal()

# Fired for every login attempt — success or failure — from LoginView.
# Phase 7's fraud app listens for this to build LoginAttempt history and
# detect brute-force patterns; nothing about this signal assumes fraud
# detection exists, so accounts stays decoupled from it either way.
login_attempted = django.dispatch.Signal()
