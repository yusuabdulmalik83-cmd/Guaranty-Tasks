from django.urls import path

from . import views

urlpatterns = [
    path("", views.MyReferralListView.as_view(), name="referral-list"),
    path("summary/", views.MyReferralSummaryView.as_view(), name="referral-summary"),
]
