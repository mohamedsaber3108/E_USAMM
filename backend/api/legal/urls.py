from django.urls import path

from .views import (
    CurrentPoliciesView, PolicyDetailView, AcceptPolicyView, MyAcceptancesView,
    ConsentPurposesView, ConsentView,
    CookieCategoriesView, CookiePreferencesView,
    PrivacyRequestListCreateView, PrivacyRequestDetailView, ProcessorsView,
)

urlpatterns = [
    path("policies/current/", CurrentPoliciesView.as_view(), name="legal-policies-current"),
    path("policies/accept/", AcceptPolicyView.as_view(), name="legal-policy-accept"),
    path("policies/<slug:slug>/", PolicyDetailView.as_view(), name="legal-policy-detail"),
    path("me/acceptances/", MyAcceptancesView.as_view(), name="legal-my-acceptances"),
    path("consent-purposes/", ConsentPurposesView.as_view(), name="legal-consent-purposes"),
    path("consent/", ConsentView.as_view(), name="legal-consent"),
    path("cookie-categories/", CookieCategoriesView.as_view(), name="legal-cookie-categories"),
    path("cookie-preferences/", CookiePreferencesView.as_view(), name="legal-cookie-preferences"),
    path("privacy-requests/", PrivacyRequestListCreateView.as_view(), name="legal-privacy-requests"),
    path("privacy-requests/<int:pk>/", PrivacyRequestDetailView.as_view(), name="legal-privacy-request-detail"),
    path("processors/", ProcessorsView.as_view(), name="legal-processors"),
]
