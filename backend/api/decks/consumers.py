"""Minimal websocket consumer: proves the transport works. No game state here."""
from channels.generic.websocket import AsyncWebsocketConsumer

from .flags import live_realtime_enabled

CLOSE_UNAUTHENTICATED = 4401
CLOSE_DISABLED = 4404
MAX_MESSAGE_CHARS = 64


def ping_reply(text: str) -> str:
    """Pure reply rule, easy to test: 'ping' gives 'pong', anything else gives 'error'."""
    if text is not None and len(text) <= MAX_MESSAGE_CHARS and text.strip().lower() == "ping":
        return "pong"
    return "error"


class PingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if not live_realtime_enabled():
            await self.close(code=CLOSE_DISABLED)
            return
        user = self.scope.get("user")
        if user is None or not getattr(user, "is_authenticated", False):
            await self.close(code=CLOSE_UNAUTHENTICATED)
            return
        await self.accept()

    async def receive(self, text_data=None, bytes_data=None):
        await self.send(text_data=ping_reply(text_data))
