"""
Engine Registry - Self-registering engine discovery.

When Django starts, each engine registers itself with the EngineRegistry.
This allows the admin dashboard to show engine status, and allows
features to query available engines dynamically.
"""

import logging

logger = logging.getLogger('engines.registry')


class EngineRegistry:
    """
    Central registry for all platform engines.
    Engines register at Django startup via AppConfig.ready().
    """

    _engines: dict[str, 'BaseEngine'] = {}

    @classmethod
    def register(cls, engine):
        """Register an engine instance."""
        cls._engines[engine.name] = engine
        logger.info(f"Engine registered: {engine.name}")

    @classmethod
    def get(cls, name: str):
        """Get a registered engine by name."""
        return cls._engines.get(name)

    @classmethod
    def all(cls) -> dict:
        """Get all registered engines."""
        return cls._engines.copy()

    @classmethod
    def status(cls) -> list[dict]:
        """Get status of all engines (for admin dashboard)."""
        return [
            {
                'name': engine.name,
                'description': engine.description,
                'enabled': engine.enabled,
                'version': engine.version,
            }
            for engine in cls._engines.values()
        ]


class BaseEngine:
    """
    Base class for all platform engines.
    Subclass this to create a new engine.
    """

    name: str = 'base'
    description: str = ''
    version: str = '1.0.0'
    enabled: bool = True

    def setup(self):
        """Called once at Django startup. Register event handlers here."""
        pass

    def teardown(self):
        """Called on shutdown (for testing)."""
        pass
