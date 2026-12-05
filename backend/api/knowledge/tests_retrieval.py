"""P15 task 7: keyword retrieve() over SourceChunk (SQLite fallback path)."""

from datetime import date, timedelta
from unittest import mock, skipUnless

from django.db import connection
from django.test import TestCase
from django.utils import timezone

from api.knowledge.models import KnowledgeSource, SourceChunk, SourceDocument
from services import kb_retrieval
from services.kb_retrieval import MAX_LIMIT, MAX_TERMS, retrieve


def make(title="S", text="s3 buckets store objects", *, use="grounding_only",
         tier="official", vendor="aws", pub=None, decay="moderate",
         heading="Storage", n=0, reviewed=True):
    src = KnowledgeSource.objects.create(
        title=title, allowed_use=use, authority_tier=tier, vendor=vendor,
        publication_date=pub, recency_decay_domain=decay,
        rights_reviewed_at=timezone.now() if reviewed else None,
    )
    doc = SourceDocument(source=src, text=text, content_hash=f"h{title}{n}")
    if reviewed and use != "metadata_only":
        doc.save()
    else:
        # bypass the model guard: simulates data written before a rights change
        SourceDocument.objects.bulk_create([doc])
    chunk = SourceChunk.objects.create(
        document=doc, order=0, text=text, heading_path=heading,
        tokens=5, checksum=f"c{title}{n}",
    )
    return src, chunk


class RetrieveBasicTests(TestCase):
    def test_finds_matching_chunk(self):
        _, c = make()
        r = retrieve("buckets")
        self.assertEqual([x.chunk.pk for x in r], [c.pk])
        self.assertGreater(r[0].score, 0)

    def test_matches_heading_and_is_case_insensitive(self):
        _, c = make(text="nothing here", heading="IAM Roles")
        self.assertEqual([x.chunk.pk for x in retrieve("iam")], [c.pk])

    def test_no_match_returns_empty(self):
        make()
        self.assertEqual(retrieve("kubernetes"), [])

    def test_no_chunks_returns_empty(self):
        self.assertEqual(retrieve("anything"), [])

    def test_empty_and_blank_query(self):
        make()
        for q in ("", "   ", "!!! ??? ...", "a", None, 5):
            with self.subTest(q=q):
                self.assertEqual(retrieve(q), [])

    def test_arabic_query(self):
        _, c = make(text="التخزين السحابي للملفات", heading="مقدمة")
        self.assertEqual([x.chunk.pk for x in retrieve("التخزين")], [c.pk])

    def test_sql_like_chars_are_plain_text(self):
        make()
        self.assertEqual(retrieve("%' zzq 1=1 --"), [])
        self.assertEqual(retrieve("_%"), [])

    def test_long_query_is_capped(self):
        make(text="alpha")
        q = " ".join(f"w{i}x" for i in range(100)) + " alpha"
        self.assertEqual(len(kb_retrieval._terms(q)), MAX_TERMS)
        retrieve(q)  # must not raise

    def test_limit_is_clamped(self):
        for i in range(3):
            make(title=f"S{i}")
        self.assertEqual(len(retrieve("buckets", limit=2)), 2)
        self.assertEqual(len(retrieve("buckets", limit=0)), 1)
        self.assertEqual(len(retrieve("buckets", limit=10**6)), 3)
        self.assertLessEqual(MAX_LIMIT, 50)

    @skipUnless(connection.vendor == "sqlite", "fallback path is SQLite only")
    def test_uses_fallback_path_on_sqlite(self):
        make()
        with mock.patch.object(kb_retrieval, "_postgres_ranks") as pg:
            retrieve("buckets")
        pg.assert_not_called()


class NormalizeArTests(TestCase):
    def test_removes_tashkeel(self):
        self.assertEqual(kb_retrieval.normalize_ar("كِتَابٌ"), "كتاب")
        self.assertEqual(kb_retrieval.normalize_ar("مُحَمَّد"), "محمد")

    def test_removes_tatweel(self):
        self.assertEqual(kb_retrieval.normalize_ar("الـــسحابة"), "السحابه")

    def test_alef_variants(self):
        for ch in ("\u0623", "\u0625", "\u0622", "\u0671"):
            with self.subTest(ch=hex(ord(ch))):
                self.assertEqual(kb_retrieval.normalize_ar(f"{ch}مر"), "\u0627مر")

    def test_teh_marbuta_and_alef_maksura(self):
        self.assertEqual(kb_retrieval.normalize_ar("مدرسة"), "مدرسه")
        self.assertEqual(kb_retrieval.normalize_ar("مستشفى"), "مستشفي")

    def test_other_text_unchanged_and_bad_types(self):
        self.assertEqual(kb_retrieval.normalize_ar("S3 Buckets"), "S3 Buckets")
        self.assertEqual(kb_retrieval.normalize_ar(None), "")
        self.assertEqual(kb_retrieval.normalize_ar(5), "")

    def test_query_variants_match_stored_text(self):
        # stored has tashkeel, alef hamza, ة and ى; query is the plain spelling
        _, c = make(text="أَمَانُ المَدْرَسَة في المستشفى", heading="h")
        for q in ("امان", "إمان", "المدرسه", "مستشفي", "المـــدرسة"):
            with self.subTest(q=q):
                self.assertEqual([x.chunk.pk for x in retrieve(q)], [c.pk])

    def test_sql_translate_strings_equal_normalize_ar(self):
        # Runs on every database: the strings the Postgres path sends to
        # translate() must do exactly what normalize_ar does, char for char.
        expr = kb_retrieval._folded_sql("text")
        self.assertEqual(expr.extra["function"], "translate")
        sql_from, sql_to = [e.value for e in expr.source_expressions[1:]]
        self.assertEqual(sql_from, kb_retrieval._AR_FROM)
        self.assertEqual(sql_to, kb_retrieval._AR_TO)
        self.assertGreater(len(sql_from), len(sql_to))  # extra chars are deleted
        for i, ch in enumerate(sql_from):
            want = sql_to[i] if i < len(sql_to) else ""
            self.assertEqual(kb_retrieval.normalize_ar(ch), want, repr(ch))
        self.assertEqual(kb_retrieval.normalize_ar("\u0649\u0629"), "\u064a\u0647")

    def test_stored_plain_matches_query_with_marks(self):
        _, c = make(text="امان المدرسه", heading="h")
        self.assertEqual([x.chunk.pk for x in retrieve("أَمَان")], [c.pk])

    def test_nearby_inputs(self):
        _, c = make(text="aws buckets الأمان", heading="h")
        # only diacritics / only tatweel: empty after normalisation, no hits
        self.assertEqual(kb_retrieval._terms("\u064e\u064f\u0651"), [])
        self.assertEqual(retrieve("\u064e\u064f\u0651"), [])
        self.assertEqual(retrieve("\u0640\u0640\u0640"), [])
        # tashkeel inside a word must not split the word
        self.assertEqual(kb_retrieval._terms("كِتَاب"), ["كتاب"])
        # mixed Arabic and English: either side matches (OR)
        self.assertEqual([x.chunk.pk for x in retrieve("buckets الامان")], [c.pk])
        self.assertEqual([x.chunk.pk for x in retrieve("zzz الامان")], [c.pk])
        self.assertEqual(retrieve("zzz yyy"), [])


class RetrieveClampTests(TestCase):
    def test_clamp_int(self):
        f = kb_retrieval._clamp_int
        self.assertEqual(f(5, 10, 1, 50), 5)
        self.assertEqual(f(0, 10, 1, 50), 1)
        self.assertEqual(f(-3, 10, 1, 50), 1)
        self.assertEqual(f(999, 10, 1, 50), 50)
        self.assertEqual(f("7", 10, 1, 50), 7)
        for bad in (None, "x", [], {}, True, float("nan"), float("inf")):
            with self.subTest(bad=bad):
                self.assertEqual(f(bad, 10, 1, 50), 10)

    def test_limit_bad_type_uses_default(self):
        for i in range(kb_retrieval.DEFAULT_LIMIT + 2):
            make(title=f"S{i}")
        self.assertEqual(len(retrieve("buckets", limit="abc")), kb_retrieval.DEFAULT_LIMIT)
        self.assertEqual(len(retrieve("buckets", limit=None)), kb_retrieval.DEFAULT_LIMIT)

    def test_max_age_days_clamped(self):
        today = date.today()
        _, recent = make(title="R", pub=today)
        _, old = make(title="O", pub=today - timedelta(days=3000))
        make(title="V", pub=today - timedelta(days=4000))
        # 10**9 is clamped to 3650: the 4000-day source stays out
        got = {x.chunk.pk for x in retrieve("buckets", max_age_days=10**9)}
        self.assertEqual(got, {recent.pk, old.pk})
        # 0 and negative are clamped to 1 day: only today's source
        for v in (0, -5):
            self.assertEqual([x.chunk.pk for x in retrieve("buckets", max_age_days=v)], [recent.pk])

    def test_max_age_days_bad_type_means_no_filter(self):
        make(title="O", pub=date(2000, 1, 1))
        make(title="U", pub=None)
        self.assertEqual(len(retrieve("buckets", max_age_days="abc")), 2)

    def test_constants(self):
        self.assertEqual((kb_retrieval.MIN_LIMIT, kb_retrieval.MAX_LIMIT), (1, 50))
        self.assertEqual((kb_retrieval.MIN_AGE_DAYS, kb_retrieval.MAX_AGE_DAYS), (1, 3650))


class RetrieveTextCapTests(TestCase):
    def test_long_chunk_text_is_capped_with_ellipsis(self):
        cap = kb_retrieval.MAX_CHUNK_CHARS
        _, c = make(text="buckets " + "x" * (cap * 2))
        r = retrieve("buckets")[0]
        self.assertEqual(len(r.text), cap)
        self.assertTrue(r.text.endswith(kb_retrieval.ELLIPSIS))
        self.assertTrue(r.text.startswith("buckets x"))
        self.assertEqual(r.chunk.pk, c.pk)

    def test_short_and_exact_text_unchanged(self):
        cap = kb_retrieval.MAX_CHUNK_CHARS
        _, c = make(title="A", text="buckets " + "y" * (cap - 8))
        _, d = make(title="B", text="buckets short")
        got = {x.chunk.pk: x.text for x in retrieve("buckets")}
        self.assertEqual(len(got[c.pk]), cap)
        self.assertFalse(got[c.pk].endswith(kb_retrieval.ELLIPSIS))
        self.assertEqual(got[d.pk], "buckets short")


class RetrieveOrTests(TestCase):
    def test_any_term_matches_and_more_terms_rank_higher(self):
        _, one = make(title="A", text="buckets only")
        _, other = make(title="B", text="lifecycle only")
        _, both = make(title="C", text="buckets and lifecycle")
        r = retrieve("buckets lifecycle")
        self.assertEqual({x.chunk.pk for x in r}, {one.pk, other.pk, both.pk})
        self.assertEqual(r[0].chunk.pk, both.pk)


@skipUnless(connection.vendor == "postgresql", "needs PostgreSQL full-text search")
class PostgresRanksTests(TestCase):
    def _ranks(self, query):
        qs = SourceChunk.objects.active().select_related("document__source")
        return {c.pk: r for c, r in kb_retrieval._postgres_ranks(qs, kb_retrieval._terms(query))}

    def test_or_semantics(self):
        _, one = make(title="A", text="buckets only")
        _, both = make(title="B", text="buckets and lifecycle")
        _, none = make(title="C", text="kubernetes")
        got = self._ranks("buckets lifecycle")  # AND would drop chunk A
        self.assertEqual(set(got), {one.pk, both.pk})
        self.assertGreater(got[both.pk], got[one.pk])
        self.assertNotIn(none.pk, got)

    def test_arabic_stored_text_is_normalised(self):
        _, c = make(text="أَمَانُ المَدْرَسَة", heading="h")
        self.assertIn(c.pk, self._ranks("امان"))
        self.assertIn(c.pk, self._ranks("المدرسه"))

    def test_empty_and_marks_only_query(self):
        make()
        self.assertEqual(retrieve("\u064e\u064f"), [])

    def test_retrieve_uses_postgres_path_and_same_score_formula(self):
        _, c = make()
        r = retrieve("buckets")[0]
        self.assertAlmostEqual(r.score, r.text_rank * r.authority * r.freshness)
        self.assertEqual(r.chunk.pk, c.pk)

    def test_hostile_query_is_plain_text(self):
        make()
        self.assertEqual(retrieve("buckets' | & ! ( ) :*"), retrieve("buckets"))


class RetrieveRankingTests(TestCase):
    def test_more_matching_terms_rank_higher(self):
        _, one = make(title="A", text="buckets only")
        _, two = make(title="B", text="buckets and lifecycle rules")
        r = retrieve("buckets lifecycle")
        self.assertEqual([x.chunk.pk for x in r], [two.pk, one.pk])

    def test_higher_authority_tier_ranks_higher(self):
        _, low = make(title="L", tier="community")
        _, high = make(title="H", tier="official")
        _, mid = make(title="M", tier="professional")
        r = retrieve("buckets")
        self.assertEqual([x.chunk.pk for x in r], [high.pk, mid.pk, low.pk])

    def test_fresher_source_ranks_higher(self):
        today = date.today()
        _, old = make(title="O", pub=today - timedelta(days=5 * 365), decay="fast")
        _, new = make(title="N", pub=today - timedelta(days=30), decay="fast")
        r = retrieve("buckets")
        self.assertEqual([x.chunk.pk for x in r], [new.pk, old.pk])
        self.assertLess(r[1].freshness, r[0].freshness)

    def test_freshness_floor_and_unknown_date(self):
        _, ancient = make(title="A", pub=date(1990, 1, 1), decay="fast")
        _, undated = make(title="U", pub=None)
        r = {x.chunk.pk: x for x in retrieve("buckets")}
        self.assertEqual(r[ancient.pk].freshness, kb_retrieval.FRESHNESS_FLOOR)
        self.assertEqual(r[undated.pk].freshness, kb_retrieval.FRESHNESS_UNKNOWN)

    def test_authority_ignores_recency_penalty(self):
        # recency is in freshness only, so an old official source is not hit twice
        src, _ = make(pub=date(2000, 1, 1), tier="official", decay="fast")
        self.assertEqual(kb_retrieval._authority(src), 0.9)

    def test_ties_break_by_chunk_id(self):
        _, a = make(title="A")
        _, b = make(title="B")
        r = retrieve("buckets")
        self.assertEqual([x.chunk.pk for x in r], sorted([a.pk, b.pk]))


class RetrieveFilterTests(TestCase):
    def test_vendor_filter(self):
        _, aws = make(title="A", vendor="aws")
        make(title="G", vendor="gcp")
        self.assertEqual([x.chunk.pk for x in retrieve("buckets", vendor="AWS")], [aws.pk])
        self.assertEqual(retrieve("buckets", vendor="azure"), [])
        self.assertEqual(len(retrieve("buckets")), 2)

    def test_allowed_use_filter_single_and_list(self):
        _, g = make(title="G", use="grounding_only")
        _, q = make(title="Q", use="quote_with_attribution")
        self.assertEqual([x.chunk.pk for x in retrieve("buckets", allowed_use="quote_with_attribution")], [q.pk])
        both = retrieve("buckets", allowed_use=["grounding_only", "quote_with_attribution"])
        self.assertEqual({x.chunk.pk for x in both}, {g.pk, q.pk})

    def test_allowed_use_unknown_level_returns_nothing(self):
        make()
        self.assertEqual(retrieve("buckets", allowed_use="bogus"), [])
        self.assertEqual(retrieve("buckets", allowed_use=[]), [])

    def test_min_authority(self):
        make(title="L", tier="community")   # 30
        _, p = make(title="P", tier="professional")  # 70
        _, o = make(title="O", tier="official")  # 90
        got = {x.chunk.pk for x in retrieve("buckets", min_authority=70)}
        self.assertEqual(got, {p.pk, o.pk})  # boundary 70 included
        got = {x.chunk.pk for x in retrieve("buckets", min_authority=71)}
        self.assertEqual(got, {o.pk})
        self.assertEqual(retrieve("buckets", min_authority=100), [])
        self.assertEqual(len(retrieve("buckets", min_authority=0)), 3)

    def test_max_age(self):
        today = date.today()
        _, new = make(title="N", pub=today - timedelta(days=10))
        make(title="O", pub=today - timedelta(days=400))
        make(title="U", pub=None)
        got = [x.chunk.pk for x in retrieve("buckets", max_age_days=365)]
        self.assertEqual(got, [new.pk])  # old and undated both left out
        edge = today - timedelta(days=365)
        _, e = make(title="E", pub=edge)
        got = {x.chunk.pk for x in retrieve("buckets", max_age_days=365)}
        self.assertEqual(got, {new.pk, e.pk})  # boundary included
        self.assertEqual(len(retrieve("buckets")), 4)

    def test_filters_combine(self):
        _, hit = make(title="H", vendor="aws", tier="official")
        make(title="X", vendor="aws", tier="community")
        make(title="Y", vendor="gcp", tier="official")
        r = retrieve("buckets", vendor="aws", min_authority=80,
                     allowed_use="grounding_only")
        self.assertEqual([x.chunk.pk for x in r], [hit.pk])


class RetrieveRightsTests(TestCase):
    def test_metadata_only_never_returns(self):
        make(title="M", use="metadata_only", reviewed=False)
        make(title="M2", use="metadata_only", reviewed=True)
        self.assertEqual(retrieve("buckets"), [])
        self.assertEqual(retrieve("buckets", allowed_use="metadata_only"), [])

    def test_unreviewed_never_returns(self):
        make(title="U", use="grounding_only", reviewed=False)
        self.assertEqual(retrieve("buckets"), [])

    def test_revoked_by_rights_change_never_returns(self):
        src, _ = make()
        self.assertEqual(len(retrieve("buckets")), 1)
        src.allowed_use = "quote_with_attribution"
        src.save()  # model revokes: flags stored text off
        self.assertEqual(retrieve("buckets"), [])
        self.assertEqual(retrieve("buckets", allowed_use="quote_with_attribution"), [])

    def test_revoked_to_metadata_only_never_returns(self):
        src, _ = make()
        src.allowed_use = "metadata_only"
        src.save()
        self.assertEqual(retrieve("buckets"), [])

    def test_revoked_flag_alone_blocks_even_if_chunks_active(self):
        src, _ = make()
        KnowledgeSource.objects.filter(pk=src.pk).update(
            ingestion_revoked_at=timezone.now()
        )
        SourceChunk.objects.update(is_active=True)
        SourceDocument.objects.update(is_active=True)
        self.assertEqual(retrieve("buckets"), [])

    def test_second_check_blocks_if_queryset_check_is_bypassed(self):
        src, _ = make()
        KnowledgeSource.objects.filter(pk=src.pk).update(rights_reviewed_at=None)
        with mock.patch.object(
            SourceChunk.objects.__class__, "active", lambda self: self.all(),
            create=True,
        ):
            self.assertEqual(retrieve("buckets"), [])

    def test_rereview_after_revoke_returns_again(self):
        src, _ = make()
        src.allowed_use = "quote_with_attribution"
        src.save()
        self.assertEqual(retrieve("buckets"), [])
        # a human re-review switches stored text back on (mark_rights_reviewed)
        from django.contrib.auth import get_user_model
        u = get_user_model().objects.create_user(
            email="rev@example.com", password="x-pass-12345"
        )
        src.refresh_from_db()
        src.mark_rights_reviewed(u)
        self.assertEqual(len(retrieve("buckets")), 1)
        self.assertEqual(len(retrieve("buckets", allowed_use="quote_with_attribution")), 1)
        self.assertEqual(retrieve("buckets", allowed_use="grounding_only"), [])

    def test_inactive_chunk_document_and_source_excluded(self):
        src, c = make()
        SourceChunk.objects.filter(pk=c.pk).update(is_active=False)
        self.assertEqual(retrieve("buckets"), [])
        SourceChunk.objects.filter(pk=c.pk).update(is_active=True)
        KnowledgeSource.objects.filter(pk=src.pk).update(is_active=False)
        self.assertEqual(retrieve("buckets"), [])

    def test_revoked_source_does_not_hide_other_sources(self):
        bad, _ = make(title="B")
        _, good = make(title="G")
        bad.allowed_use = "redistributable"
        bad.save()
        self.assertEqual([x.chunk.pk for x in retrieve("buckets")], [good.pk])
