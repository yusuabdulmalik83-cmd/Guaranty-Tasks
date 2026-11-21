from django.urls import path

from . import views

urlpatterns = [
    path("", views.WalletSummaryView.as_view(), name="wallet-summary"),
    path("transactions/", views.WalletTransactionListView.as_view(), name="wallet-transactions"),
]
