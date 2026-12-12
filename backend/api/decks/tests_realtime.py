"""Tests for the live classroom ASGI wiring (RQ-064, ADR-P21-002).

Flag-off tests need no extra package. Tests that need `channels` skip cleanly if it
is not installed. The memory test opens N fake consumers in this process (no network,
in-memory channel layer) and prints the memory used per connection.
"""
import asyncio
import gc
import tracemalloc
import unittest

from django.test import SimpleTestCase, override_settings

from .flags import live_realtime_enabled
from .realtime import build_application

try:
    import channels  # noqa: F401

    HAS_CHANNELS = True
except ImportError:
    HAS_CHANNELS = False

MEMORY_TEST_CONNECTIONS = 200
# Loose ceiling so the test catches a leak or a huge per-connection object, not noise.
MAX_BYTES_PER_CONNECTION = 64 * 1024


class _Sentinel:
    pass


class FlagOffTests(SimpleTestCase):
    def test_flag_default_is_off(self):
        self.assertFalse(live_realtime_enabled())

    def test_flag_off_returns_plain_django_app(self):
        app = _Sentinel()
        self.assertIs(build_application(app), app)

    @override_settings(LIVE_REALTIME_ENABLED=False)
    def test_flag_explicit_false_returns_plain_django_app(self):
        app = _Sentinel()
        self.assertIs(build_application(app), app)

    def test_asgi_module_has_no_websocket_route_when_off(self):
        from config.asgi import application

        self.assertFalse(hasattr(application, "application_mapping"))


@unittest.skipUnless(HAS_CHANNELS, "channels is not installed: skipping websocket tests")
class FlagOnTests(SimpleTestCase):
    @override_settings(LIVE_REALTIME_ENABLED=True)
    def test_flag_on_mounts_websocket_router(self):
        app = _Sentinel()
        built = build_application(app)
        self.assertIsNot(built, app)
        self.assertIs(built.application_mapping["http"], app)
        self.assertIn("websocket", built.application_mapping)

    def test_ping_reply_rule(self):
        from .consumers import ping_reply

        self.assertEqual(ping_reply("ping"), "pong")
        self.assertEqual(ping_reply(" PING "), "pong")
        self.assertEqual(ping_reply("x" * 1000), "error")
        self.assertEqual(ping_reply(None), "error")


def _rss_kb() -> int:
    with open("/proc/self/statm") as handle:
        return int(handle.read().split()[1]) * 4


class _User:
    is_authenticated = True


@unittest.skipUnless(HAS_CHANNELS, "channels is not installed: skipping websocket memory test")
class MemoryPerConnectionTest(SimpleTestCase):
    @override_settings(
        LIVE_REALTIME_ENABLED=True,
        CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}},
    )
    def test_memory_per_connection(self):
        from channels.testing import WebsocketCommunicator

        from .consumers import PingConsumer

        async def run():
            gc.collect()
            tracemalloc.start()
            rss_before = _rss_kb()
            base, _ = tracemalloc.get_traced_memory()
            comms = []
            for _ in range(MEMORY_TEST_CONNECTIONS):
                comm = WebsocketCommunicator(PingConsumer.as_asgi(), "/ws/live/ping/")
                comm.scope["user"] = _User()
                connected, _ = await comm.connect()
                self.assertTrue(connected)
                comms.append(comm)
            current, _ = tracemalloc.get_traced_memory()
            rss_after = _rss_kb()
            await comms[0].send_to(text_data="ping")
            self.assertEqual(await comms[0].receive_from(), "pong")
            for comm in comms:
                await comm.disconnect()
            tracemalloc.stop()
            return (current - base) / len(comms), (rss_after - rss_before) * 1024 / len(comms)

        py_bytes, rss_bytes = asyncio.run(run())
        print(
            "\nMEMORY N=%d: python heap %.0f bytes per connection, RSS %.0f bytes per connection"
            % (MEMORY_TEST_CONNECTIONS, py_bytes, rss_bytes)
        )
        self.assertLess(py_bytes, MAX_BYTES_PER_CONNECTION)
