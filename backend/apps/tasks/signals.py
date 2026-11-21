import django.dispatch

# Fired when a task becomes ACTIVE — either created that way, or updated
# from some other status into ACTIVE. Phase 9's notifications app listens
# for this to broadcast a "new task available" notification. Fired from
# the admin views (apps.tasks.views), not a service method, since task
# create/update in this app is plain serializer.save() with no richer
# service layer to hang the signal off of.
task_published = django.dispatch.Signal()
