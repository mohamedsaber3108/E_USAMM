"""PR 157 security review fixes: vault-off, URL rules, DNS pinning, name filter, deadline, caps.

Every socket, DNS lookup and TLS wrap is mocked. Fake secrets only.
"""

import http.client
import os
import ssl
from unittest import mock

from cryptography.fernet import Fernet
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings

from api.admin_ai.models import AIProviderCredential
from services import ai_model_discovery as disc
from services import ai_providers

FAKE_KEY = "FAKE-api-key-0123456789-abcdef"
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
PUBLIC = "93.184.216.34"  # a public example address; nothing connects to it


def addrs(*ips):
    return [(2, 1, 6, "", (ip, 443)) for ip in ips]


class VaultOffTests(TestCase):
    def setUp(self):
        p = override_settings(CACHES=LOCMEM)
        p.enable()
        self.addCleanup(p.disable)
        cache.clear()
        p = mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        p.start()
        self.addCleanup(p.stop)

    @override_settings(AI_VAULT_ENABLED=False)
    def test_vault_off_never_touches_the_http_layer(self):
        cred = AIProviderCredential(provider="openai", label="a", is_active=True)
        cred.set_secret({"api_key": FAKE_KEY})
        cred.save()
        with mock.patch.object(disc, "_https_get_json") as get, mock.patch.object(
            disc, "_PinnedHTTPSConnection"
        ) as conn, mock.patch("http.client.HTTPSConnection") as stdconn, mock.patch(
            "socket.getaddrinfo"
        ) as dns, mock.patch("socket.create_connection") as sock, mock.patch("boto3.client") as boto, mock.patch(
            "boto3.Session"
        ) as sess:
            results = [disc.discover_credential(cred), disc.discover_credential(cred, refresh=True)]
            for provider in ("bedrock", "openai", "anthropic", "google_gemini", "openai_compatible", "azure_openai"):
                results.append(disc.discover_for_provider(provider))
                results.append(disc.discover_for_provider(provider, refresh=True))
            results.append(disc.check_route_models("openai", ["m"])[0])
        for m in (get, conn, stdconn, dns, sock, boto, sess):
            m.assert_not_called()
        statuses = [r.status for r in results[:-1]]
        self.assertTrue(all(s in (disc.STATUS_NO_KEY, disc.STATUS_UNSUPPORTED) for s in statuses), statuses)
        self.assertEqual(results[-1], "warn")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_discover_for_provider_checks_secret_format(self):
        cred = AIProviderCredential(provider="openai_compatible", label="a", is_active=True)
        cred.set_secret({"api_key": FAKE_KEY, "base_url": "https://llm.example.com/v1"})
        cred.save()
        resolved = mock.Mock(source="vault", credential_id=cred.pk, version=1, region="")
        bad = {"api_key": FAKE_KEY, "base_url": "http://llm.example.com/v1"}
        with mock.patch("services.ai_credentials.resolve", return_value=resolved), mock.patch(
            "services.ai_credentials.secret_for", return_value=bad
        ), mock.patch.object(disc, "_https_get_json") as get:
            result = disc.discover_for_provider("openai_compatible")
        self.assertEqual(result.status, disc.STATUS_NO_KEY)
        get.assert_not_called()


@override_settings(AI_VAULT_ENABLED=True)
class CompatibleUrlTests(SimpleTestCase):
    """_fetch_openai_compatible runs the PR 135 validator on every call, before any DNS or request."""

    def fetch(self, base_url):
        return disc._fetch_openai_compatible({"api_key": FAKE_KEY, "base_url": base_url}, "")

    def test_bad_urls_are_refused_before_dns_and_http(self):
        bad = [
            "http://llm.example.com/v1",  # not https
            "https://llm.example.com:8443/v1",  # not port 443
            "https://user:pw@llm.example.com/v1",  # userinfo
            "https://llm.example.com/v1?x=1",  # query
            "https://169.254.169.254/v1",  # metadata
            "https://127.0.0.1/v1",
            "https://10.0.0.5/v1",
            "https://192.168.1.1/v1",
            "https://[::1]/v1",  # IPv6 loopback literal
            "https://[fe80::1]/v1",  # IPv6 link-local literal
            "https://[::ffff:169.254.169.254]/v1",  # mapped metadata
            "https://2130706433/v1",  # decimal-encoded 127.0.0.1
            "https://0x7f000001/v1",  # hex-encoded
            "https://localhost/v1",
            "https://metadata.google.internal/v1",
            "https://box.local/v1",
        ]
        with mock.patch("socket.getaddrinfo") as dns, mock.patch.object(disc, "_https_get_json") as get:
            for url in bad:
                with self.assertRaises(ValueError, msg=url):
                    self.fetch(url)
        dns.assert_not_called()
        get.assert_not_called()

    def test_good_url_reaches_the_http_layer(self):
        with mock.patch.object(disc, "_https_get_json", return_value={"data": [{"id": "m-a"}]}) as get:
            self.assertEqual(self.fetch("https://llm.example.com/v1/"), ["m-a"])
        self.assertEqual(get.call_args[0][0], "https://llm.example.com/v1/models")


class ResolveTests(SimpleTestCase):
    def test_public_name_returns_first_ip(self):
        with mock.patch("socket.getaddrinfo", return_value=addrs(PUBLIC)):
            self.assertEqual(disc.resolve_public_ip("llm.example.com"), PUBLIC)

    def test_private_answer_is_refused(self):
        for ip in ("10.0.0.5", "127.0.0.1", "169.254.169.254", "::1", "fe80::1", "::ffff:10.0.0.1"):
            with mock.patch("socket.getaddrinfo", return_value=addrs(ip)):
                with self.assertRaises(ValueError, msg=ip):
                    disc.resolve_public_ip("llm.example.com")

    def test_two_answers_one_private_is_refused(self):
        for order in ((PUBLIC, "10.0.0.5"), ("10.0.0.5", PUBLIC)):
            with mock.patch("socket.getaddrinfo", return_value=addrs(*order)):
                with self.assertRaises(ValueError):
                    disc.resolve_public_ip("llm.example.com")

    def test_empty_answer_is_refused(self):
        with mock.patch("socket.getaddrinfo", return_value=[]):
            with self.assertRaises(ValueError):
                disc.resolve_public_ip("llm.example.com")

    def test_ip_blocked_public_name_and_old_alias(self):
        import ipaddress

        self.assertIs(ai_providers._ip_blocked, ai_providers.ip_blocked)
        self.assertTrue(ai_providers.ip_blocked(ipaddress.ip_address("10.0.0.1")))
        self.assertFalse(ai_providers.ip_blocked(ipaddress.ip_address(PUBLIC)))


class FakeTLS:
    def __init__(self):
        self.sent = b""
        self.timeouts = []

    def sendall(self, data):
        self.sent += data

    def settimeout(self, value):
        self.timeouts.append(value)

    def close(self):
        pass


class PinningTests(SimpleTestCase):
    def test_dials_checked_ip_but_names_host_for_sni_header_and_cert(self):
        raw, tls = mock.Mock(), FakeTLS()
        with mock.patch("socket.getaddrinfo", return_value=addrs(PUBLIC)) as dns, mock.patch(
            "socket.create_connection", return_value=raw
        ) as dial, mock.patch.object(ssl.SSLContext, "wrap_socket", return_value=tls) as wrap:
            conn = disc._PinnedHTTPSConnection("llm.example.com", PUBLIC, disc.time.monotonic() + 5)
            conn.request("GET", "/v1/models", headers={"Accept": "application/json"})
        self.assertEqual(dial.call_args[0][0], (PUBLIC, 443))  # the IP we checked
        self.assertEqual(wrap.call_args[1]["server_hostname"], "llm.example.com")  # SNI and cert name
        self.assertIn(b"Host: llm.example.com\r\n", tls.sent)
        self.assertEqual(conn._tls_context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(conn._tls_context.check_hostname)
        dns.assert_not_called()  # the connection never resolves again

    def test_rebinding_second_dns_answer_is_never_used(self):
        answers = [addrs(PUBLIC), addrs("127.0.0.1")]  # the second lookup would be the attack
        tls = FakeTLS()
        resp = mock.Mock(status=200)
        resp.read1.side_effect = [b'{"data": []}', b""]
        with mock.patch("socket.getaddrinfo", side_effect=answers) as dns, mock.patch(
            "socket.create_connection", return_value=mock.Mock()
        ) as dial, mock.patch.object(ssl.SSLContext, "wrap_socket", return_value=tls), mock.patch.object(
            http.client.HTTPSConnection, "getresponse", return_value=resp
        ):
            disc._https_get_json("https://llm.example.com/v1/models", {})
        self.assertEqual(dns.call_count, 1)
        self.assertEqual(dial.call_args[0][0], (PUBLIC, 443))

    def test_private_answer_means_no_connection(self):
        with mock.patch("socket.getaddrinfo", return_value=addrs(PUBLIC, "10.0.0.5")), mock.patch(
            "socket.create_connection"
        ) as dial:
            with self.assertRaises(ValueError):
                disc._https_get_json("https://llm.example.com/v1/models", {})
        dial.assert_not_called()

    def test_http_layer_refuses_bad_urls_itself(self):
        with mock.patch("socket.getaddrinfo") as dns:
            for url in ("http://a.example.com/x", "https://a.example.com:444/x", "https://u:p@a.example.com/x"):
                with self.assertRaises(ValueError, msg=url):
                    disc._https_get_json(url, {})
        dns.assert_not_called()


class FakeConn:
    """Stands in for _PinnedHTTPSConnection: scripted status and body chunks."""

    def __init__(self, status=200, chunks=(), on_read=None):
        self.sock = mock.Mock()
        self.resp = mock.Mock(status=status)
        self.chunks = list(chunks)
        self.on_read = on_read
        self.resp.read1.side_effect = self._read1
        self.closed = False

    def _read1(self, n):
        if self.on_read:
            self.on_read()
        return self.chunks.pop(0) if self.chunks else b""

    def request(self, *a, **k):
        pass

    def getresponse(self):
        return self.resp

    def close(self):
        self.closed = True


class TransferTests(SimpleTestCase):
    def get(self, conn):
        with mock.patch("socket.getaddrinfo", return_value=addrs(PUBLIC)), mock.patch.object(
            disc, "_PinnedHTTPSConnection", return_value=conn
        ):
            return disc._https_get_json("https://llm.example.com/v1/models", {})

    def test_body_is_read_in_chunks(self):
        conn = FakeConn(chunks=[b'{"data": [{"id"', b': "m-a"}]}'])
        self.assertEqual(self.get(conn), {"data": [{"id": "m-a"}]})
        self.assertTrue(conn.closed)

    def test_size_cap(self):
        with mock.patch.object(disc, "MAX_BODY_BYTES", 10):
            conn = FakeConn(chunks=[b"x" * 6, b"x" * 6])
            with self.assertRaisesRegex(ValueError, "too large"):
                self.get(conn)
            self.assertTrue(conn.closed)
            self.assertEqual(self.get(FakeConn(chunks=[b"[1,2,3,4]"])), [1, 2, 3, 4])  # 9 bytes: at the cap, fine

    def test_redirect_is_an_error_and_not_followed(self):
        for status in (301, 302, 307, 308):
            conn = FakeConn(status=status, chunks=[b"{}"])
            with self.assertRaises(ValueError, msg=status):
                self.get(conn)
            conn.resp.read1.assert_not_called()

    def test_non_200_is_an_error(self):
        with self.assertRaises(ValueError):
            self.get(FakeConn(status=500, chunks=[b"{}"]))

    @override_settings(AI_DISCOVERY_DEADLINE_SECONDS=5)
    def test_total_deadline_stops_a_slow_drip(self):
        clock = [100.0]

        def tick():
            clock[0] += 2  # each read takes 2 s: the third pushes past 5 s

        conn = FakeConn(chunks=[b"x"] * 50, on_read=tick)
        with mock.patch.object(disc.time, "monotonic", side_effect=lambda: clock[0]):
            with self.assertRaises(TimeoutError):
                self.get(conn)
        self.assertLess(len(conn.chunks), 49)  # stopped early, did not drain
        self.assertTrue(conn.closed)

    def test_deadline_setting_default_and_junk(self):
        self.assertEqual(disc._deadline_seconds(), 10)
        for junk in ("abc", 0, -3, None):
            with override_settings(AI_DISCOVERY_DEADLINE_SECONDS=junk):
                self.assertEqual(disc._deadline_seconds(), 10)
        with override_settings(AI_DISCOVERY_DEADLINE_SECONDS="3"):
            self.assertEqual(disc._deadline_seconds(), 3)


class NameFilterTests(SimpleTestCase):
    def test_clean_names(self):
        ok = ["gpt-4o", "anthropic.claude-3:0", "models/x", "a@b+c", "A" * 200, "9x"]
        bad = ["A" * 201, "<script>alert(1)</script>", "a<b>", "", "-lead", ".lead", "a b", "ok\n", "é", None, 5]
        self.assertEqual(disc.clean_names(ok + bad), ok)

    @override_settings(AI_VAULT_ENABLED=True)
    def test_run_drops_bad_names_from_a_fetcher(self):
        fetch = mock.Mock(return_value=["m-a", "x" * 201, "<b>m</b>", ""])
        with mock.patch.dict(disc._FETCHERS, {"openai": fetch}), override_settings(CACHES=LOCMEM):
            result = disc._run("openai", {"api_key": FAKE_KEY}, "", "k", True)
        self.assertEqual((result.status, result.models), ("ok", ["m-a"]))

    @override_settings(AI_VAULT_ENABLED=True)
    def test_all_bad_names_means_empty(self):
        fetch = mock.Mock(return_value=["<b>", ""])
        with mock.patch.dict(disc._FETCHERS, {"openai": fetch}), override_settings(CACHES=LOCMEM):
            self.assertEqual(disc._run("openai", {"api_key": FAKE_KEY}, "", "k", True).status, disc.STATUS_EMPTY)


class RotateVersionTests(TestCase):
    def test_rotate_with_new_base_url_bumps_version(self):
        with mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            cred = AIProviderCredential(provider="openai_compatible", label="a", is_active=True)
            cred.set_secret({"api_key": FAKE_KEY, "base_url": "https://one.example.com/v1"})
            cred.save()
            self.assertEqual(cred.version, 1)
            cred.set_secret({"api_key": FAKE_KEY, "base_url": "https://two.example.com/v1"})
            cred.save()
            cred.refresh_from_db()
            self.assertEqual(cred.version, 2)
            key1 = disc._cache_key("openai_compatible", "vault", cred.pk, 1, "")
            key2 = disc._cache_key("openai_compatible", "vault", cred.pk, cred.version, "")
            self.assertNotEqual(key1, key2)  # the model cache cannot serve the old URL's list
