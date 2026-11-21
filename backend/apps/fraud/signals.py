import django.dispatch

# Fired after every SecurityEvent is recorded, regardless of user. Phase 9's
# notifications app listens and decides for itself which event types are
# worth surfacing to the affected user as a "security warning" (a new
# device login, repeated failed logins) versus ones that only matter to an
# admin reviewer (rapid account creation, submission/withdrawal/referral
# velocity) — fraud itself stays agnostic of what happens with this.
security_event_recorded = django.dispatch.Signal()
