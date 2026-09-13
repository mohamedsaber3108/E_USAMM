"""
Engine Setup - Called once at Django startup via AppConfig.ready().

Initializes all engines and registers their event handlers.
This is the single entry point that activates the engine architecture.
"""

import logging

logger = logging.getLogger('engines')

_initialized = False


def initialize_engines():
    """
    Initialize all platform engines. Safe to call multiple times
    (only runs once due to guard flag).
    """
    global _initialized
    if _initialized:
        return

    _initialized = True
    logger.info("Initializing E-USAM Engine Architecture...")

    from .localization import localization_engine
    from .arabic_engine import arabic_engine
    from .gamification import gamification_engine
    from .notifications import notification_engine
    from .content import content_engine
    from .analytics import analytics_engine
    from .permissions import permissions_engine
    from .certificates import certificate_engine
    from .ai_coach import ai_coach_engine
    from .onboarding import onboarding_engine
    from .career import career_engine

    # Setup each engine (registers handlers)
    localization_engine.setup()
    arabic_engine.setup()
    gamification_engine.setup()
    notification_engine.setup()
    content_engine.setup()
    analytics_engine.setup()
    permissions_engine.setup()
    certificate_engine.setup()
    ai_coach_engine.setup()
    onboarding_engine.setup()
    career_engine.setup()

    from .registry import EngineRegistry
    engines = EngineRegistry.all()
    logger.info(f"Engine Architecture ready: {len(engines)} engines loaded")
    for name, engine in engines.items():
        logger.info(f"  - {name} v{engine.version}: {engine.description}")
