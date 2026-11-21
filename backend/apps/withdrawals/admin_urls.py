from django.urls import path

from . import views

urlpatterns = [
    path("", views.AdminWithdrawalListView.as_view(), name="admin-withdrawal-list"),
    path("<uuid:pk>/", views.AdminWithdrawalDetailView.as_view(), name="admin-withdrawal-detail"),
    path("<uuid:withdrawal_id>/approve/", views.AdminApproveWithdrawalView.as_view(), name="admin-withdrawal-approve"),
    path("<uuid:withdrawal_id>/reject/", views.AdminRejectWithdrawalView.as_view(), name="admin-withdrawal-reject"),
    path("<uuid:withdrawal_id>/process/", views.AdminProcessWithdrawalView.as_view(), name="admin-withdrawal-process"),
]
