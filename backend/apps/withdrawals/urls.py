from django.urls import path

from . import views

urlpatterns = [
    path("", views.MyWithdrawalListView.as_view(), name="withdrawal-list"),
    path("request/", views.RequestWithdrawalView.as_view(), name="withdrawal-request"),
    path("<uuid:pk>/", views.MyWithdrawalDetailView.as_view(), name="withdrawal-detail"),
    path("<uuid:withdrawal_id>/cancel/", views.CancelWithdrawalView.as_view(), name="withdrawal-cancel"),
]
