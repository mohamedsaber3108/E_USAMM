"""RQ-139: P15 T9 embeddings, P15-S2-T01 URL fetch job, P15-S2-T02 duplicate detection.

The AI client and the network are mocked in every test: no model call, no socket.
"""

import json
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from api.admin_ai.flags import is_enabled
from api.admin_ai.models import AILimit, FeatureFlag
from api.core.models import AIUsageLog
from api.knowledge.models import (
    ChunkDuplicate, KnowledgeSource, KnowledgeUpdateAlert, SourceChunk, SourceDocument,
)
from services import kb_fetch
from services.ai_service import EMBEDDING_MODELS, BedrockClient, embedding_model_id
from services.kb_dedup import jaccard
from services.kb_embed import cosine, embed_pending
from api.knowledge.models import ingestion_allowed
from services.kb_ingest import ingest_pending, store_document


def words(prefix, n=300):
    return " ".join(f"{prefix}{i % 97}x{i}" for i in range(n))


def reviewed(title="rq139 src", **kw):
    return KnowledgeSource.objects.create(
        title=title, allowed_use="grounding_only", rights_reviewed_at=timezone.now(), **kw
    )


def flag(key, on=True):
    FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": on})


class Base(TestCase):
    def setUp(self):
        KnowledgeSource.objects.all().delete()


class DuplicateTests(Base):
    def test_jaccard_basics(self):
        self.assertEqual(jaccard("a b c d e f g", "a b c d e f g"), 1.0)
        self.assertEqual(jaccard("a b c d e f g", "h i j k l m n"), 0.0)
        self.assertEqual(jaccard("", "a b c"), 0.0)

    def test_same_text_in_a_second_document_stores_no_chunk(self):
        src = reviewed()
        a, _ = store_document(src, words("alpha"))
        n = SourceChunk.objects.filter(document=a).count()
        self.assertGreater(n, 0)
        b = SourceDocument.objects.create(source=src, text=words("alpha"), content_hash="other")
        report = ingest_pending(source_id=src.pk)
        self.assertEqual(SourceChunk.objects.filter(document=b).count(), 0)
        self.assertEqual(report["chunks_duplicate"], n)
        self.assertEqual(report["documents_all_duplicate"], 1)
        b.refresh_from_db()
        self.assertFalse(b.is_active)  # switched off, not deleted
        again = ingest_pending(source_id=src.pk)  # not chunked again
        self.assertEqual(again["documents_chunked"], 0)
        self.assertEqual(again["documents_skipped_inactive"], 1)

    def test_small_change_is_not_hidden_by_default(self):
        """A page where one word (a number, a date) changed must be kept."""
        src = reviewed()
        base = words("beta", 120)
        store_document(src, base)
        edited = base.replace("beta5x5", "betaCHANGED", 1)
        b = SourceDocument.objects.create(source=src, text=edited, content_hash="near")
        report = ingest_pending(source_id=src.pk)
        self.assertEqual(SourceChunk.objects.filter(document=b).count(), 1)
        self.assertEqual(report["chunks_near_duplicate"], 0)
        self.assertFalse(ChunkDuplicate.objects.exists())

    def test_threshold_is_a_setting(self):
        src = reviewed()
        base = words("beta", 120)
        a, _ = store_document(src, base)
        edited = base.replace("beta5x5", "betaCHANGED", 1)
        b = SourceDocument.objects.create(source=src, text=edited, content_hash="near")
        with override_settings(KB_NEAR_DUPLICATE_JACCARD=0.9):
            report = ingest_pending(source_id=src.pk)
        self.assertEqual(SourceChunk.objects.filter(document=b).count(), 0)
        self.assertEqual(report["chunks_near_duplicate"], 1)
        row = ChunkDuplicate.objects.get()  # shown in admin
        self.assertEqual((row.document_id, row.kind), (b.pk, "near"))
        self.assertGreaterEqual(row.similarity, 0.9)
        self.assertEqual(row.matched_chunk.document_id, a.pk)

    def test_bad_threshold_setting_falls_back(self):
        from services.kb_dedup import DEFAULT_NEAR_JACCARD, near_threshold

        for bad in ("x", None, float("nan")):
            with override_settings(KB_NEAR_DUPLICATE_JACCARD=bad):
                self.assertEqual(near_threshold(), DEFAULT_NEAR_JACCARD)
        with override_settings(KB_NEAR_DUPLICATE_JACCARD=0.1):
            self.assertEqual(near_threshold(), 0.5)

    def test_case_and_punctuation_only_change_is_hidden(self):
        src = reviewed()
        base = words("theta", 120)
        store_document(src, base)
        b = SourceDocument.objects.create(
            source=src, text=base.upper().replace(" ", ",  "), content_hash="fmt")
        report = ingest_pending(source_id=src.pk)
        self.assertEqual(SourceChunk.objects.filter(document=b).count(), 0)
        self.assertEqual(report["chunks_near_duplicate"] + report["chunks_duplicate"], 1)
        self.assertEqual(ChunkDuplicate.objects.filter(document=b).count(), 1)

    def test_different_text_is_kept(self):
        src = reviewed()
        store_document(src, words("gamma"))
        b = SourceDocument.objects.create(source=src, text=words("delta"), content_hash="d")
        report = ingest_pending(source_id=src.pk)
        self.assertGreater(SourceChunk.objects.filter(document=b).count(), 0)
        self.assertEqual(report["chunks_duplicate"], 0)
        self.assertEqual(report["chunks_near_duplicate"], 0)

    def test_other_source_keeps_its_own_copy(self):
        store_document(reviewed("one"), words("eps"))
        two = reviewed("two")
        doc, _ = store_document(two, words("eps"))
        self.assertGreater(SourceChunk.objects.filter(document=doc).count(), 0)

    def test_dry_run_writes_nothing(self):
        src = reviewed()
        store_document(src, words("zeta"))
        b = SourceDocument.objects.create(source=src, text=words("zeta"), content_hash="dry")
        report = ingest_pending(source_id=src.pk, dry_run=True)
        self.assertEqual(report["documents_all_duplicate"], 1)
        b.refresh_from_db()
        self.assertTrue(b.is_active)


class FakeBody:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data


class FakeRuntime:
    """Stands in for the Bedrock runtime client."""

    def __init__(self, vector=(0.6, 0.8), fail=False):
        self.vector, self.fail, self.calls = list(vector), fail, []

    def invoke_model(self, **kw):
        self.calls.append(kw)
        if self.fail:
            raise RuntimeError("boom")
        return {"body": FakeBody(json.dumps(
            {"embedding": self.vector, "inputTextTokenCount": 7}).encode())}


def client_with(runtime):
    c = BedrockClient()
    c._bedrock_runtime = runtime
    c._client_key = None  # marks the client as injected by a test
    return c


GATES_OPEN = [
    mock.patch("services.ai_switches.is_off", return_value=False),
    mock.patch("services.ai_budget.legacy_breach", return_value=False),
    mock.patch("services.ai_budget.reserve_call", return_value=True),
]


class EmbedClientTests(Base):
    def setUp(self):
        super().setUp()
        for p in GATES_OPEN:
            p.start()
            self.addCleanup(p.stop)

    def test_model_id_comes_from_registry(self):
        rt = FakeRuntime()
        vec = client_with(rt).embed("hello world", feature="embedding")
        self.assertEqual(vec, [0.6, 0.8])
        self.assertEqual(rt.calls[0]["modelId"], EMBEDDING_MODELS["titan_embed"].model_id)
        self.assertEqual(embedding_model_id(), EMBEDDING_MODELS["titan_embed"].model_id)

    def test_call_is_logged_with_feature_tag(self):
        from services.ai_usage_log import feature_tag

        with feature_tag("kb_ingest"):
            client_with(FakeRuntime()).embed("hello world", feature="embedding")
        row = AIUsageLog.objects.get()
        self.assertEqual(row.feature, "embedding:kb_ingest")
        self.assertEqual(row.input_tokens, 7)
        self.assertTrue(row.success)

    def test_failure_returns_none_and_logs_failure(self):
        self.assertIsNone(client_with(FakeRuntime(fail=True)).embed("hello"))
        self.assertFalse(AIUsageLog.objects.get().success)

    def test_blank_text_makes_no_call(self):
        rt = FakeRuntime()
        self.assertIsNone(client_with(rt).embed("   "))
        self.assertEqual(rt.calls, [])

    def test_switch_off_makes_no_call(self):
        rt = FakeRuntime()
        with mock.patch("services.ai_switches.is_off", return_value=True):
            self.assertIsNone(client_with(rt).embed("hello"))
        self.assertEqual(rt.calls, [])


def set_global_cap():
    return AILimit.objects.create(
        level="global", feature_group="", metric="cost_usd", amount=10, period="month", enabled=True)


class GlobalCapTests(Base):
    """Owner rule: no AI spend before the global cap is set."""

    def setUp(self):
        super().setUp()
        for p in GATES_OPEN:
            p.start()
            self.addCleanup(p.stop)
        flag("kb.embeddings")
        store_document(reviewed(), words("cap"))

    def test_flag_on_but_no_cap_refuses_and_logs_once(self):
        rt = FakeRuntime()
        with self.assertLogs("services.kb_embed", level="WARNING") as logs:
            report = embed_pending(client=client_with(rt))
        self.assertEqual(report["refused"], "no_global_cap")
        self.assertEqual(rt.calls, [])
        self.assertEqual(len(logs.records), 1)
        self.assertFalse(SourceChunk.objects.exclude(embedding=None).exists())
        self.assertFalse(AIUsageLog.objects.exists())

    def test_disabled_cap_does_not_count(self):
        cap = set_global_cap()
        AILimit.objects.filter(pk=cap.pk).update(enabled=False)
        self.assertEqual(embed_pending(client=client_with(FakeRuntime()))["refused"], "no_global_cap")

    def test_with_cap_it_runs(self):
        set_global_cap()
        rt = FakeRuntime()
        report = embed_pending(client=client_with(rt))
        self.assertEqual(report["refused"], "")
        self.assertGreater(report["chunks_embedded"], 0)

    def test_dry_run_is_not_refused(self):
        self.assertEqual(embed_pending(dry_run=True)["refused"], "")


class EmbedPendingTests(Base):
    def setUp(self):
        super().setUp()
        for p in GATES_OPEN:
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch("services.kb_embed.ai_limits.needs_global_cap", return_value=False)
        p.start()
        self.addCleanup(p.stop)

    def test_blocked_chunks_do_not_starve_the_rest(self):
        flag("kb.embeddings")
        blocked = reviewed("blocked")
        store_document(blocked, words("blk", 600))
        n_blocked = SourceChunk.objects.count()
        good = reviewed("good")
        store_document(good, words("ok", 300))
        # rights pass the queryset filter but fail the second check for the first source
        real = ingestion_allowed
        with mock.patch("services.kb_embed.ingestion_allowed",
                        side_effect=lambda s: s.pk != blocked.pk and real(s)):
            rt = FakeRuntime()
            report = embed_pending(limit=1, client=client_with(rt))
        self.assertEqual(report["chunks_skipped_rights"], n_blocked)
        self.assertEqual(report["chunks_embedded"], 1)  # the limit was not used up by blocked rows
        self.assertEqual(SourceChunk.objects.exclude(embedding=None).get().document.source_id, good.pk)

    def test_stops_after_five_failures_in_a_row(self):
        flag("kb.embeddings")
        store_document(reviewed(), words("many", 6000))
        self.assertGreater(SourceChunk.objects.count(), 6)
        rt = FakeRuntime(fail=True)
        report = embed_pending(limit=50, client=client_with(rt))
        self.assertEqual(report["chunks_failed"], 5)

    def test_job_raises_so_rq_retries_when_every_call_failed(self):
        from tasks.kb_ingest_tasks import EmbeddingRunFailed, run_embedding_job

        flag("kb.embeddings")
        store_document(reviewed(), words("job"))
        with mock.patch("services.kb_embed.BedrockClient", return_value=client_with(FakeRuntime(fail=True))):
            with self.assertRaises(EmbeddingRunFailed):
                run_embedding_job(5)

    def test_job_returns_report_on_success_and_on_refusal(self):
        from tasks.kb_ingest_tasks import run_embedding_job

        store_document(reviewed(), words("job"))
        self.assertEqual(run_embedding_job(5)["flag_on"], False)  # flag off: no raise, no call

    def test_enqueue_uses_rq_retry(self):
        from tasks.kb_ingest_tasks import enqueue_embedding_job

        queue = mock.Mock()
        with mock.patch("django_rq.get_queue", return_value=queue):
            enqueue_embedding_job(7)
        kwargs = queue.enqueue.call_args.kwargs
        self.assertEqual(kwargs["retry"].max, 3)
        self.assertEqual(kwargs["retry"].intervals, [60, 300, 900])

    def test_flag_defaults_off(self):
        self.assertFalse(is_enabled("kb.embeddings"))
        self.assertFalse(is_enabled("kb.url_fetch"))

    def test_flag_off_makes_no_call(self):
        src = reviewed()
        store_document(src, words("emb"))
        rt = FakeRuntime()
        report = embed_pending(client=client_with(rt))
        self.assertFalse(report["flag_on"])
        self.assertEqual(rt.calls, [])
        self.assertFalse(SourceChunk.objects.exclude(embedding=None).exists())

    def test_dry_run_counts_and_makes_no_call(self):
        src = reviewed()
        store_document(src, words("emb"))
        rt = FakeRuntime()
        report = embed_pending(dry_run=True, client=client_with(rt))
        self.assertGreater(report["chunks_pending"], 0)
        self.assertEqual(rt.calls, [])

    def test_flag_on_embeds_and_second_run_does_nothing(self):
        flag("kb.embeddings")
        src = reviewed()
        store_document(src, words("emb"))
        n = SourceChunk.objects.count()
        rt = FakeRuntime()
        report = embed_pending(client=client_with(rt))
        self.assertEqual(report["chunks_embedded"], n)
        c = SourceChunk.objects.first()
        self.assertEqual(c.embedding, [0.6, 0.8])
        self.assertEqual(c.embedding_model, embedding_model_id())
        self.assertIsNotNone(c.embedded_at)
        self.assertEqual(set(AIUsageLog.objects.values_list("feature", flat=True)), {"embedding:kb_ingest"})
        calls = len(rt.calls)
        again = embed_pending(client=client_with(rt))
        self.assertEqual(again["chunks_embedded"], 0)
        self.assertEqual(len(rt.calls), calls)

    def test_limit_caps_the_run(self):
        flag("kb.embeddings")
        store_document(reviewed(), words("emb", 3000))
        self.assertGreater(SourceChunk.objects.count(), 1)
        rt = FakeRuntime()
        self.assertEqual(embed_pending(limit=1, client=client_with(rt))["chunks_embedded"], 1)

    def test_revoked_source_is_not_sent(self):
        flag("kb.embeddings")
        src = reviewed()
        store_document(src, words("emb"))
        KnowledgeSource.objects.filter(pk=src.pk).update(ingestion_revoked_at=timezone.now())
        rt = FakeRuntime()
        embed_pending(client=client_with(rt))
        self.assertEqual(rt.calls, [])

    def test_failed_call_stores_nothing(self):
        flag("kb.embeddings")
        store_document(reviewed(), words("emb"))
        report = embed_pending(client=client_with(FakeRuntime(fail=True)))
        self.assertEqual(report["chunks_embedded"], 0)
        self.assertGreater(report["chunks_failed"], 0)
        self.assertFalse(SourceChunk.objects.exclude(embedding=None).exists())

    def test_command_dry_run(self):
        store_document(reviewed(), words("emb"))
        out = StringIO()
        call_command("embed_knowledge", "--dry-run", stdout=out)
        self.assertTrue(json.loads(out.getvalue())["dry_run"])

    def test_cosine(self):
        self.assertAlmostEqual(cosine([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(cosine([1, 0], [0, 1]), 0.0)
        self.assertEqual(cosine([1], [1, 2]), 0.0)
        self.assertEqual(cosine([], [1]), 0.0)


PUBLIC = [(2, 1, 6, "", ("93.184.216.34", 80))]
HTML = (b"<html><head><title>Guide</title><script>evil()</script></head><body>"
        b"<h1>Storage</h1><p>" + words("page").encode() + b"</p></body></html>")


def fake_raw(routes, seen=None):
    """routes: url -> (status, ctype, body, location[, headers]). seen collects (url, ip, headers)."""
    def _raw(url, ip, extra_headers=None):
        if seen is not None:
            seen.append((url, ip, dict(extra_headers or {})))
        r = routes.get(url, (404, "", b"", None))
        return (*r, {}) if len(r) == 4 else r
    return _raw


class FetchTests(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch("services.kb_fetch.socket.getaddrinfo", return_value=PUBLIC)
        p.start()
        self.addCleanup(p.stop)
        self.url = "https://example.org/guide"

    def run_fetch(self, source, routes):
        with mock.patch("services.kb_fetch._raw_get", fake_raw(routes)):
            return kb_fetch.fetch_source(source)

    def ok_routes(self, body=HTML, ctype="text/html; charset=utf-8"):
        return {
            "https://example.org/robots.txt": (200, "text/plain", b"User-agent: *\nAllow: /\n", None),
            self.url: (200, ctype, body, None),
        }

    def test_flag_off_makes_no_network_call(self):
        src = reviewed(url=self.url)
        raw = mock.Mock()
        with mock.patch("services.kb_fetch._raw_get", raw):
            self.assertEqual(kb_fetch.fetch_source(src)["status"], "flag_off")
        raw.assert_not_called()

    def test_metadata_only_is_refused_before_network(self):
        flag("kb.url_fetch")
        src = KnowledgeSource.objects.create(title="m", url=self.url)  # metadata_only default
        raw = mock.Mock()
        with mock.patch("services.kb_fetch._raw_get", raw):
            self.assertEqual(kb_fetch.fetch_source(src)["status"], "refused_rights")
        raw.assert_not_called()

    def test_unreviewed_is_refused(self):
        flag("kb.url_fetch")
        src = KnowledgeSource.objects.create(title="u", url=self.url, allowed_use="grounding_only")
        self.assertEqual(self.run_fetch(src, self.ok_routes())["status"], "refused_rights")
        self.assertFalse(SourceDocument.objects.exists())

    def test_stores_and_chunks_with_headings(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        report = self.run_fetch(src, self.ok_routes())
        self.assertEqual(report["status"], "stored")
        doc = SourceDocument.objects.get()
        self.assertEqual(doc.title, "Guide")
        self.assertNotIn("evil", doc.text)
        self.assertTrue(doc.text.startswith("# Storage"))
        self.assertGreater(SourceChunk.objects.filter(document=doc).count(), 0)

    @override_settings(KB_URL_MIN_REFETCH_HOURS=0)
    def test_same_page_again_is_unchanged_and_changed_page_alerts(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        self.run_fetch(src, self.ok_routes())
        self.assertEqual(self.run_fetch(src, self.ok_routes())["status"], "unchanged")
        self.assertEqual(SourceDocument.objects.count(), 1)
        newer = HTML.replace(b"Storage", b"Compute")
        self.assertEqual(self.run_fetch(src, self.ok_routes(newer))["status"], "stored")
        self.assertEqual(KnowledgeUpdateAlert.objects.filter(source=src).count(), 1)

    def test_robots_disallow_refuses(self):
        flag("kb.url_fetch")
        routes = self.ok_routes()
        routes["https://example.org/robots.txt"] = (200, "text/plain", b"User-agent: *\nDisallow: /\n", None)
        self.assertEqual(self.run_fetch(reviewed(url=self.url), routes)["status"], "refused_robots_disallow")
        self.assertFalse(SourceDocument.objects.exists())

    def test_robots_server_error_refuses(self):
        flag("kb.url_fetch")
        routes = self.ok_routes()
        routes["https://example.org/robots.txt"] = (503, "", b"", None)
        self.assertEqual(self.run_fetch(reviewed(url=self.url), routes)["status"], "refused_robots_unavailable")

    def test_pdf_is_refused(self):
        flag("kb.url_fetch")
        report = self.run_fetch(reviewed(url=self.url), self.ok_routes(b"%PDF-1.4", "application/pdf"))
        self.assertEqual(report["status"], "refused_pdf_unsupported")

    def test_private_address_is_refused(self):
        flag("kb.url_fetch")
        with mock.patch("services.kb_fetch.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("10.0.0.5", 80))]):
            report = self.run_fetch(reviewed(url="http://intranet.local/x"), {})
        self.assertEqual(report["status"], "refused_address_not_public")

    def test_bad_scheme_is_refused(self):
        flag("kb.url_fetch")
        self.assertEqual(self.run_fetch(reviewed(url="ftp://example.org/x"), {})["status"], "refused_bad_url")

    def test_redirect_to_private_address_is_refused(self):
        flag("kb.url_fetch")
        routes = self.ok_routes()
        routes[self.url] = (302, "", b"", "http://internal.example/secret")
        answers = iter([PUBLIC, PUBLIC, [(2, 1, 6, "", ("127.0.0.1", 80))]])  # robots, page, redirect
        with mock.patch("services.kb_fetch.socket.getaddrinfo", side_effect=lambda *a, **k: next(answers)):
            report = self.run_fetch(reviewed(url=self.url), routes)
        self.assertEqual(report["status"], "refused_address_not_public")

    # ---- DNS rebinding: resolve once, connect to the checked address -------------------------

    def test_connection_goes_to_the_checked_public_ip_not_a_second_dns_answer(self):
        """A resolver that answers public first and private second: only the first is ever used."""
        flag("kb.url_fetch")
        answers = iter([
            [(2, 1, 6, "", ("93.184.216.34", 443))],  # first lookup: public
            [(2, 1, 6, "", ("10.0.0.5", 443))],  # any later lookup: private (rebinding)
        ])
        lookups = []

        def resolver(host, port, *a, **k):
            lookups.append(host)
            return next(answers)

        connected = []

        def fake_connect(address, timeout=None, *a, **k):
            connected.append(address)
            raise OSError("stop here")  # no real socket

        with mock.patch("services.kb_fetch.socket.getaddrinfo", side_effect=resolver), \
                mock.patch("services.kb_fetch.socket.create_connection", side_effect=fake_connect):
            with self.assertRaises(kb_fetch.FetchRefused) as ctx:
                kb_fetch._get("https://example.org/page")
        self.assertEqual(ctx.exception.code, "network_error")
        self.assertEqual(lookups, ["example.org"])  # resolved exactly once for this hop
        self.assertEqual(connected, [("93.184.216.34", 443)])  # pinned to the checked address

    def test_pinned_https_keeps_host_name_for_tls_and_host_header(self):
        conn = kb_fetch._PinnedHTTPS("example.org", 443, "93.184.216.34", 5)
        self.assertEqual(conn.host, "example.org")  # server_hostname and Host header use this
        self.assertEqual(conn._ip, "93.184.216.34")
        self.assertTrue(conn._context.check_hostname)  # certificate still verified

    def test_every_redirect_hop_is_resolved_and_pinned_separately(self):
        flag("kb.url_fetch")
        seen = []
        routes = self.ok_routes()
        routes[self.url] = (302, "", b"", "https://cdn.example.net/guide")
        routes["https://cdn.example.net/guide"] = (200, "text/html", HTML, None)
        by_host = {"example.org": "93.184.216.34", "cdn.example.net": "151.101.1.1"}
        with mock.patch("services.kb_fetch.socket.getaddrinfo",
                        side_effect=lambda h, p, *a, **k: [(2, 1, 6, "", (by_host[h], p))]), \
                mock.patch("services.kb_fetch._raw_get", fake_raw(routes, seen)):
            kb_fetch._get(self.url)
        self.assertEqual([(u, ip) for u, ip, _h in seen],
                         [(self.url, "93.184.216.34"), ("https://cdn.example.net/guide", "151.101.1.1")])

    def test_ipv4_mapped_private_address_is_refused(self):
        flag("kb.url_fetch")
        with mock.patch("services.kb_fetch.socket.getaddrinfo",
                        return_value=[(10, 1, 6, "", ("::ffff:10.0.0.5", 80, 0, 0))]):
            report = self.run_fetch(reviewed(url=self.url), {})
        self.assertEqual(report["status"], "refused_address_not_public")

    # ---- do not re-fetch an unchanged page ------------------------------------------------

    def test_second_run_inside_the_interval_makes_no_network_call(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        self.run_fetch(src, self.ok_routes())
        src.refresh_from_db()
        self.assertIsNotNone(src.last_fetched_at)
        raw = mock.Mock()
        with mock.patch("services.kb_fetch._raw_get", raw):
            self.assertEqual(kb_fetch.fetch_source(src)["status"], "skipped_recent")
        raw.assert_not_called()

    def test_after_the_interval_a_conditional_get_is_sent_and_304_is_unchanged(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        routes = self.ok_routes()
        routes[self.url] = (200, "text/html", HTML, None, {"etag": '"v1"', "last-modified": "Mon, 01 Jan 2024 00:00:00 GMT"})
        self.run_fetch(src, routes)
        src.refresh_from_db()
        self.assertEqual((src.fetch_etag, src.fetch_last_modified), ('"v1"', "Mon, 01 Jan 2024 00:00:00 GMT"))
        KnowledgeSource.objects.filter(pk=src.pk).update(
            last_fetched_at=timezone.now() - timedelta(hours=25))
        src.refresh_from_db()
        seen = []
        routes[self.url] = (304, "", b"", None)
        with mock.patch("services.kb_fetch._raw_get", fake_raw(routes, seen)):
            report = kb_fetch.fetch_source(src)
        page_call = [h for u, _ip, h in seen if u == self.url][0]
        self.assertEqual(page_call["If-None-Match"], '"v1"')
        self.assertEqual(page_call["If-Modified-Since"], "Mon, 01 Jan 2024 00:00:00 GMT")
        self.assertEqual(report["status"], "unchanged")
        self.assertEqual(SourceDocument.objects.count(), 1)
        src.refresh_from_db()
        self.assertGreater(src.last_fetched_at, timezone.now() - timedelta(minutes=1))

    def test_interval_is_a_setting(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        self.run_fetch(src, self.ok_routes())
        src.refresh_from_db()
        with override_settings(KB_URL_MIN_REFETCH_HOURS=0):
            self.assertNotEqual(self.run_fetch(src, self.ok_routes())["status"], "skipped_recent")

    def test_command_skips_a_source_fetched_inside_the_window(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        self.run_fetch(src, self.ok_routes())
        out = StringIO()
        call_command("fetch_knowledge_sources", "--dry-run", stdout=out)
        self.assertEqual(json.loads(out.getvalue())["due"], [])

    # ---- last error per source -----------------------------------------------------------

    def test_failure_is_kept_on_the_source_and_cleared_by_a_good_fetch(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        routes = self.ok_routes()
        routes["https://example.org/robots.txt"] = (200, "text/plain", b"User-agent: *\nDisallow: /\n", None)
        self.run_fetch(src, routes)
        src.refresh_from_db()
        self.assertEqual(src.last_fetch_error, "refused_robots_disallow")
        self.assertIsNotNone(src.last_fetch_error_at)
        KnowledgeSource.objects.filter(pk=src.pk).update(last_fetch_error_at=timezone.now() - timedelta(hours=25))
        src.refresh_from_db()
        self.assertEqual(self.run_fetch(src, self.ok_routes())["status"], "stored")
        src.refresh_from_db()
        self.assertEqual((src.last_fetch_error, src.last_fetch_error_at), ("", None))

    def test_a_failed_try_waits_out_the_interval(self):
        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        self.run_fetch(src, {})  # robots 404 ok, page 404 -> http_404
        src.refresh_from_db()
        self.assertEqual(src.last_fetch_error, "refused_http_404")
        self.assertEqual(self.run_fetch(src, self.ok_routes())["status"], "skipped_recent")

    def test_job_crash_is_recorded(self):
        from tasks.kb_ingest_tasks import run_url_fetch_job

        flag("kb.url_fetch")
        src = reviewed(url=self.url)
        with mock.patch("services.kb_fetch.fetch_text", side_effect=ValueError("x")):
            out = run_url_fetch_job(src.pk)
        self.assertEqual(out["status"], "failed_ValueError")
        src.refresh_from_db()
        self.assertEqual(src.last_fetch_error, "failed_ValueError")

    def test_admin_list_shows_the_error_column(self):
        from django.contrib import admin as dj_admin

        src = reviewed(url=self.url, last_fetch_error="refused_robots_disallow")
        model_admin = dj_admin.site._registry[KnowledgeSource]
        self.assertIn("fetch_error", model_admin.list_display)
        self.assertEqual(model_admin.fetch_error(src), "refused_robots_disallow")
        self.assertIn("آخر", model_admin.fetch_error.short_description)  # Arabic label

    def test_command_dry_run_lists_due_sources_only(self):
        due = reviewed("due", url=self.url)
        reviewed("no url")
        KnowledgeSource.objects.create(title="metadata", url=self.url)
        out = StringIO()
        call_command("fetch_knowledge_sources", "--dry-run", stdout=out)
        self.assertEqual(json.loads(out.getvalue())["due"], [due.pk])
