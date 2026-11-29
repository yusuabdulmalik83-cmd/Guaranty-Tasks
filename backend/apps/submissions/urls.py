from django.urls import path

from . import views

urlpatterns = [
    path("", views.MySubmissionListView.as_view(), name="submission-list"),
    path("<uuid:pk>/", views.MySubmissionDetailView.as_view(), name="submission-detail"),
    path("<uuid:submission_id>/submit-proof/", views.SubmitProofView.as_view(), name="submission-submit-proof"),
    path("<uuid:submission_id>/complete/", views.CompleteTaskView.as_view(), name="submission-complete"),
]
