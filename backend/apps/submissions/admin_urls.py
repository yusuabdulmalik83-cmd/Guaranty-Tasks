from django.urls import path

from . import views

urlpatterns = [
    path("", views.AdminSubmissionListView.as_view(), name="admin-submission-list"),
    path("<uuid:pk>/", views.AdminSubmissionDetailView.as_view(), name="admin-submission-detail"),
    path(
        "<uuid:submission_id>/under-review/",
        views.AdminMarkUnderReviewView.as_view(),
        name="admin-submission-under-review",
    ),
    path("<uuid:submission_id>/approve/", views.AdminApproveSubmissionView.as_view(), name="admin-submission-approve"),
    path("<uuid:submission_id>/reject/", views.AdminRejectSubmissionView.as_view(), name="admin-submission-reject"),
]
