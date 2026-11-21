from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("-date_joined",)
    list_display = (
        "email",
        "full_name",
        "status",
        "admin_role",
        "is_email_verified",
        "is_staff",
        "date_joined",
    )
    list_filter = ("status", "admin_role", "is_email_verified", "is_staff")
    search_fields = ("email", "full_name", "referral_code")
    readonly_fields = ("id", "date_joined", "updated_at", "referral_code")

    fieldsets = (
        (None, {"fields": ("id", "email", "password")}),
        ("Profile", {"fields": ("full_name", "referral_code", "referred_by")}),
        ("Status", {"fields": ("status", "is_email_verified", "admin_role")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important dates", {"fields": ("last_login", "date_joined", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "password1", "password2"),
            },
        ),
    )
