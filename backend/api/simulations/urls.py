from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SimulationTemplateViewSet, SimulationSessionViewSet
from .views_dynamic import DynamicSimulationViewSet

router = DefaultRouter()
router.register(r'templates', SimulationTemplateViewSet, basename='simulation-template')
router.register(r'sessions', SimulationSessionViewSet, basename='simulation-session')
router.register(r'dynamic', DynamicSimulationViewSet, basename='dynamic-simulation')

urlpatterns = [
    path('', include(router.urls)),
]
