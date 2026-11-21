from django.urls import path

from . import views

urlpatterns = [
    path("transactions/", views.AdminWalletTransactionListView.as_view(), name="admin-wallet-transactions"),
    path("adjust/", views.AdminAdjustBalanceView.as_view(), name="admin-wallet-adjust"),
]
