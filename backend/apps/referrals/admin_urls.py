from django.urls import path

from . import views

urlpatterns = [
    path("", views.AdminReferralListView.as_view(), name="admin-referral-list"),
    path("<uuid:referral_id>/block/", views.AdminBlockReferralView.as_view(), name="admin-referral-block"),
]
