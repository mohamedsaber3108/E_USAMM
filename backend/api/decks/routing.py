"""Websocket routes. Imported only when LIVE_REALTIME_ENABLED is on (see realtime.py).

Only a ping route for now. LiveSession consumers arrive in RQ-065 (P21-A5-T3).
"""
from django.urls import path

from .consumers import PingConsumer

websocket_urlpatterns = [
    path("ws/live/ping/", PingConsumer.as_asgi()),
]
