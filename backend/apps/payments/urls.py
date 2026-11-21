from django.urls import path

from .views import PaymentWebhookView

urlpatterns = [
    path("", PaymentWebhookView.as_view(), name="payment-webhook"),
]
