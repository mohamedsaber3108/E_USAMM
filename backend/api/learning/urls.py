from django.urls import path

from . import views_review

urlpatterns = [
    path("review/today/", views_review.ReviewTodayView.as_view(), name="learning-review-today"),
    path("review/seed/", views_review.ReviewSeedView.as_view(), name="learning-review-seed"),
    path("review/<int:item_id>/rate/", views_review.ReviewRateView.as_view(), name="learning-review-rate"),
]
