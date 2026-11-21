from django.contrib import admin

from .models import Referral


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    """Read-only. Blocking a referral (or any other status change) should
    go through ReferralService via the API, which enforces the
    can't-block-an-already-rewarded-referral rule.
    """

    list_display = ("referrer", "referred_user", "status", "qualified_at", "rewarded_at", "created_at")
    list_filter = ("status",)
    search_fields = ("referrer__email", "referred_user__email")
    readonly_fields = [f.name for f in Referral._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
