"""Minimal websocket consumer: proves the transport works. No game state here."""
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from .flags import live_realtime_enabled, live_sessions_enabled

CLOSE_UNAUTHENTICATED = 4401
CLOSE_DISABLED = 4404
MAX_MESSAGE_CHARS = 64


def ping_reply(text: str) -> str:
    """Pure reply rule, easy to test: 'ping' gives 'pong', anything else gives 'error'."""
    if text is not None and len(text) <= MAX_MESSAGE_CHARS and text.strip().lower() == "ping":
        return "pong"
    return "error"


@database_sync_to_async
def _seat(user, session_id):
    """(allowed, payload). Allowed: staff, the presenter, or a joined participant. Payload has no names."""
    from . import live
    from .models import LiveSession

    s = LiveSession.objects.filter(pk=session_id).first()
    if s is None:
        return False, None
    ok = user.is_staff or s.presenter_id == user.pk or live.participant_for(session_id, user) is not None
    return ok, live.push_payload(s) if ok else None


class LiveSessionConsumer(AsyncWebsocketConsumer):
    """Pushes {version, index, status} when the server state changes. The client then reads the real state
    from the poll endpoint, so authorisation and the answer-key boundary live in one place (HTTP).
    Sending "resync" returns the current version at once. There is no write path here.
    """

    async def connect(self):
        from . import live

        if not live_sessions_enabled():
            await self.close(code=CLOSE_DISABLED)
            return
        user = self.scope.get("user")
        if user is None or not getattr(user, "is_authenticated", False):
            await self.close(code=CLOSE_UNAUTHENTICATED)
            return
        self.session_id = self.scope["url_route"]["kwargs"]["sid"]
        ok, payload = await _seat(user, self.session_id)
        if not ok:
            await self.close(code=CLOSE_DISABLED)  # same close for "no such session" and "not yours"
            return
        if self.channel_layer is None:  # no CHANNEL_LAYERS configured: clients fall back to the poll endpoint
            await self.close(code=CLOSE_DISABLED)
            return
        self.group = live.group_name(self.session_id)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self.send(text_data=json.dumps(payload))

    async def disconnect(self, code):
        if getattr(self, "group", None):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if text_data is not None and len(text_data) <= MAX_MESSAGE_CHARS and text_data.strip().lower() == "resync":
            _ok, payload = await _seat(self.scope["user"], self.session_id)
            if payload:
                await self.send(text_data=json.dumps(payload))
                return
        await self.send(text_data="error")

    async def live_state(self, event):  # group_send type "live.state"
        await self.send(text_data=json.dumps({k: event[k] for k in ("type", "version", "index", "status")}))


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
