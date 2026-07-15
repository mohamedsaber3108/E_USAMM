from django.urls import path
from .views import (
    BrandAssetsView,
    LandingPageContentView,
    TestimonialsView,
    FeaturedTestimonialsView,
    WelcomeMessageView,
)

urlpatterns = [
    # Brand Assets
    path("brand-assets/", BrandAssetsView.as_view(), name="brand-assets"),
    # Landing Page Content
    path("landing-content/", LandingPageContentView.as_view(), name="landing-content"),
    # Testimonials
    path("testimonials/", TestimonialsView.as_view(), name="testimonials"),
    path("testimonials/featured/", FeaturedTestimonialsView.as_view(), name="featured-testimonials"),
    # Welcome Messages
    path("welcome-message/", WelcomeMessageView.as_view(), name="welcome-message"),
]
