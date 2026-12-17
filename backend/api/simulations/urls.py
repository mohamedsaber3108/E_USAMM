from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SimulationTemplateViewSet,
    SimulationSessionViewSet,
    DomainSpecializationViewSet,
    CareerJourneyViewSet,
    SimulationSequenceViewSet,
    UserCareerJourneyViewSet,
)
from .views_dynamic import DynamicSimulationViewSet
from .views_risk_mitigation import (
    SmartRecommendationViewSet,
    RecommendationReasonViewSet,
    SimulationVersionViewSet,
    DomainUpdateCycleViewSet,
    SimulationFeedbackViewSet,
    unlock_simulation,
    get_recommendation_reasons,
    create_recommendation,
)
from .views_admin import generate_simulation, confirm_simulation
from . import views_admin_scenarios, views_admin_daily

router = DefaultRouter()
router.register(r'templates', SimulationTemplateViewSet, basename='simulation-templates')
router.register(r'sessions', SimulationSessionViewSet, basename='simulation-sessions')
router.register(r'dynamic', DynamicSimulationViewSet, basename='dynamic-simulations')
router.register(r'specializations', DomainSpecializationViewSet, basename='specializations')
router.register(r'career-journeys', CareerJourneyViewSet, basename='career-journeys')
router.register(r'sequences', SimulationSequenceViewSet, basename='sequences')
router.register(r'user-journeys', UserCareerJourneyViewSet, basename='user-journeys')
router.register(r'recommendations', SmartRecommendationViewSet, basename='recommendations')
router.register(r'recommendation-reasons', RecommendationReasonViewSet, basename='recommendation-reasons')
router.register(r'versions', SimulationVersionViewSet, basename='versions')
router.register(r'domain-cycles', DomainUpdateCycleViewSet, basename='domain-cycles')
router.register(r'feedback', SimulationFeedbackViewSet, basename='feedback')

urlpatterns = [
    # P04 engine v2 runtime API (every route is 404 unless SIM_ENGINE_V2_ENABLED)
    path('sim/v2/instructor/', include('api.simulations.urls_instructor')),
    path('sim/v2/', include('api.simulations.urls_v2')),

    # Admin simulation generation endpoint
    path('admin/scenarios/', views_admin_scenarios.ScenarioListView.as_view(), name='admin-scenarios'),
    path('admin/scenarios/publish/', views_admin_scenarios.ScenarioPublishView.as_view(), name='admin-scenarios-publish'),
    path('admin/daily/', views_admin_daily.AdminDailyView.as_view(), name='admin-simulation-daily'),
    path('admin/generate/', generate_simulation, name='admin-simulation-generate'),
    path('admin/generate/confirm/', confirm_simulation, name='admin-simulation-confirm'),

    # Risk mitigation endpoints
    path('', include(router.urls)),
    path('unlock/', unlock_simulation, name='unlock-simulation'),
    path('recommendation-reasons/', get_recommendation_reasons, name='get-recommendation-reasons'),
    path('create-recommendation/', create_recommendation, name='create-recommendation'),
]
