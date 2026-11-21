from django.contrib import admin

from .models import Withdrawal


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    """Read-only. Approving/rejecting/processing here would bypass
    WithdrawalService entirely — no wallet reservation/reversal, no
    PaymentTransaction audit trail, no status-transition guards. Reviews
    always go through the admin API.
    """

    list_display = ("user", "amount", "destination_type", "status", "created_at", "paid_at")
    list_filter = ("status", "destination_type")
    search_fields = ("user__email", "provider_transaction_id")
    readonly_fields = [f.name for f in Withdrawal._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
