from django.contrib import admin

from .models import Wallet, WalletTransaction


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    """Read-only. Editing `balance` here would bypass WalletService
    entirely — no ledger entry, no idempotency key, no non-negative check.
    Use the admin-adjustment API endpoint instead, which always creates a
    corresponding WalletTransaction.
    """

    list_display = ("user", "balance", "created_at", "updated_at")
    search_fields = ("user__email",)
    readonly_fields = ("id", "user", "balance", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    """Read-only — the model itself also refuses updates/deletes (see
    WalletTransaction.save/delete), this just keeps the admin UI from
    showing editable-looking fields.
    """

    list_display = ("wallet", "transaction_type", "amount", "balance_after", "created_at")
    list_filter = ("transaction_type",)
    search_fields = ("wallet__user__email", "idempotency_key")
    readonly_fields = [f.name for f in WalletTransaction._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
