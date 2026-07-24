"""
Bundle URLs - E-USAM Platform
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BundleViewSet, UserBundleViewSet, BundlePromotionViewSet

router = DefaultRouter()
router.register(r'bundles', BundleViewSet, basename='bundle')
router.register(r'user-bundles', UserBundleViewSet, basename='user-bundle')
router.register(r'promotions', BundlePromotionViewSet, basename='promotion')

urlpatterns = [
    path('', include(router.urls)),
]