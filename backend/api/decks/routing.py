"""Websocket routes. Imported only when LIVE_REALTIME_ENABLED is on (see realtime.py).

A ping route and the live session push (RQ-065). The poll endpoint is the fallback and needs none of this.
"""
from django.urls import path

from .consumers import LiveSessionConsumer, PingConsumer

websocket_urlpatterns = [
    path("ws/live/ping/", PingConsumer.as_asgi()),
    path("ws/live/session/<int:sid>/", LiveSessionConsumer.as_asgi()),
]
