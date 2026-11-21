from django.contrib import admin

from .models import EmailVerification, PasswordReset


class _ReadOnlyCodeAdmin(admin.ModelAdmin):
    """Codes are never editable from admin — only inspectable (e.g. to see
    whether a support ticket's user actually has an unexpired, unused code
    outstanding). code_hash is a one-way hash, so it's safe to display, but
    there's no legitimate reason for an admin to hand-edit these records.
    """

    list_display = ("user", "is_used", "attempts", "max_attempts", "expires_at", "created_at")
    list_filter = ("is_used",)
    search_fields = ("user__email",)
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(EmailVerification)
class EmailVerificationAdmin(_ReadOnlyCodeAdmin):
    pass


@admin.register(PasswordReset)
class PasswordResetAdmin(_ReadOnlyCodeAdmin):
    pass
