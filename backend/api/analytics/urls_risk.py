from django.urls import path

from .views_risk import AtRiskLearnerView, AtRiskSettingsView

urlpatterns = [
    path("settings/", AtRiskSettingsView.as_view(), name="admin-at-risk-settings"),
    path("<int:user_id>/", AtRiskLearnerView.as_view(), name="admin-at-risk-learner"),
]
