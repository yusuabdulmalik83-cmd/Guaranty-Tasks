from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "reward_amount", "daily_limit", "max_completions", "created_at")
    list_filter = ("status", "category", "verification_method")
    search_fields = ("title", "description")
    readonly_fields = ("id", "created_by", "created_at", "updated_at")
