"""RQ-139: P15 T9 embeddings, P15-S2-T01 URL fetch job, P15-S2-T02 duplicate detection.

The AI client and the network are mocked in every test: no model call, no socket.
"""

import json
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from api.admin_ai.flags import is_enabled
from api.admin_ai.models import FeatureFlag
from api.core.models import AIUsageLog
from api.knowledge.models import (
    KnowledgeSource, KnowledgeUpdateAlert, SourceChunk, SourceDocument,
)
from services import kb_fetch
from services.ai_service import EMBEDDING_MODELS, BedrockClient, embedding_model_id
from services.kb_dedup import jaccard
from services.kb_embed import cosine, embed_pending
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

    def test_near_duplicate_with_one_word_changed_is_dropped(self):
        src = reviewed()
        base = words("beta", 120)
        store_document(src, base)
        edited = base.replace("beta5x5", "betaCHANGED", 1)
        b = SourceDocument.objects.create(source=src, text=edited, content_hash="near")
        report = ingest_pending(source_id=src.pk)
        self.assertEqual(SourceChunk.objects.filter(document=b).count(), 0)
        self.assertEqual(report["chunks_near_duplicate"], 1)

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


class EmbedPendingTests(Base):
    def setUp(self):
        super().setUp()
        for p in GATES_OPEN:
            p.start()
            self.addCleanup(p.stop)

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


def fake_raw(routes):
    """routes: url -> (status, ctype, body, location)."""
    def _raw(url, opener=None):
        return routes.get(url, (404, "", b"", None))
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
        answers = iter([PUBLIC, PUBLIC, PUBLIC, [(2, 1, 6, "", ("127.0.0.1", 80))]])
        with mock.patch("services.kb_fetch.socket.getaddrinfo", side_effect=lambda *a, **k: next(answers)):
            report = self.run_fetch(reviewed(url=self.url), routes)
        self.assertEqual(report["status"], "refused_address_not_public")

    def test_command_dry_run_lists_due_sources_only(self):
        due = reviewed("due", url=self.url)
        reviewed("no url")
        KnowledgeSource.objects.create(title="metadata", url=self.url)
        out = StringIO()
        call_command("fetch_knowledge_sources", "--dry-run", stdout=out)
        self.assertEqual(json.loads(out.getvalue())["due"], [due.pk])
