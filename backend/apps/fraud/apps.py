from django.apps import AppConfig


class FraudConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.fraud"
    verbose_name = "Fraud"

    def ready(self):
        from . import receivers  # noqa: F401
