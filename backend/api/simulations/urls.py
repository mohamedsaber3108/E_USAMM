from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SimulationTemplateViewSet, SimulationSessionViewSet

router = DefaultRouter()
router.register(r'templates', SimulationTemplateViewSet, basename='simulation-template')
router.register(r'sessions', SimulationSessionViewSet, basename='simulation-session')

urlpatterns = [
    path('', include(router.urls)),
]
