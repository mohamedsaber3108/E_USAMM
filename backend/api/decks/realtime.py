"""ASGI wiring for the live classroom (ADR-P21-002).

build_application() returns the plain Django app unless LIVE_REALTIME_ENABLED is on
AND the channels package is installed. With the flag off no websocket route exists.
Nothing from `channels` is imported at module level, so the WSGI app and tests do
not need it.
"""
import logging

from .flags import live_realtime_enabled

logger = logging.getLogger(__name__)


def build_application(django_app):
    if not live_realtime_enabled():
        return django_app
    try:
        from channels.auth import AuthMiddlewareStack
        from channels.routing import ProtocolTypeRouter, URLRouter
        from channels.security.websocket import AllowedHostsOriginValidator

        from .routing import websocket_urlpatterns
    except ImportError:
        logger.error("LIVE_REALTIME_ENABLED is on but channels is not installed; websocket route not mounted")
        return django_app
    return ProtocolTypeRouter(
        {
            "http": django_app,
            "websocket": AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(websocket_urlpatterns))),
        }
    )
