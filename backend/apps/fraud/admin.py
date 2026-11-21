from django.contrib import admin

from .models import Device, LoginAttempt, SecurityEvent


class _ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Device)
class DeviceAdmin(_ReadOnlyAdmin):
    list_display = ("user", "fingerprint", "login_count", "last_seen_at", "is_trusted")
    search_fields = ("user__email", "fingerprint")


@admin.register(LoginAttempt)
class LoginAttemptAdmin(_ReadOnlyAdmin):
    list_display = ("email", "was_successful", "ip_address", "created_at")
    list_filter = ("was_successful",)
    search_fields = ("email", "ip_address")


@admin.register(SecurityEvent)
class SecurityEventAdmin(_ReadOnlyAdmin):
    """Read-only even for the resolution fields — resolving an event must
    go through FraudService.resolve_event (via the admin API) so the
    corresponding risk_score decrement always happens alongside it. A raw
    admin edit here could mark something resolved without ever touching
    the score.
    """

    list_display = ("user", "event_type", "points_awarded", "resolved", "created_at")
    list_filter = ("event_type", "resolved")
    search_fields = ("user__email",)
    readonly_fields = [f.name for f in SecurityEvent._meta.fields]
