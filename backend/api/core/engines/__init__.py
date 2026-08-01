"""
E-USAM Engine Architecture
===========================

Reusable engine layer that standardizes behavior across all platform features.
Every engine extends existing functionality - nothing is replaced.

Engines:
- EventBus: Decoupled event-driven communication between features
- ProgressEngine: Unified progress tracking for any trackable entity
- LocalizationEngine: Consistent bilingual content resolution
- GamificationEngine: Event-driven XP/badge/streak automation
- ContentEngine: Standardized content lifecycle (create, translate, validate)
- NotificationEngine: Event-driven notification dispatch
- AnalyticsEngine: Automatic activity tracking
- PermissionsEngine: Centralized role-based access control
- CertificateEngine: Unified certificate generation, verification, and revocation
- AICoachEngine: Intelligent learning assistance with event-driven triggers
- OnboardingEngine: Standardized user onboarding with progress tracking
- CareerEngine: Career path recommendations and intelligent job matching
"""

from .event_bus import EventBus, event_handler
from .registry import EngineRegistry

__all__ = ['EventBus', 'event_handler', 'EngineRegistry']
