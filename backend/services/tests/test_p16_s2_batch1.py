"""P16 slice 2 batch 1: asset quota (T3, gate 5 input) and gate 3 overlap (T6)."""

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.utils import timezone

from api.courses.models import Card
from api.knowledge.models import (
    Concept, CourseConceptMap, GenerationAudit, KnowledgeAsset, KnowledgeSource,
    SourceChunk, SourceDocument,
)
from services import kb_asset_quota as quota
from services import quality_bar as qb
from services.tests.test_quality_bar import CourseFixtureMixin

TWENTY = " ".join(f"word{i}" for i in range(20))


class QuotaTests(CourseFixtureMixin, TestCase):
    def _map(self, course, concept):
        CourseConceptMap.objects.create(
            concept=concept, content_type=ContentType.objects.get_for_model(course), object_id=course.pk
        )

    def _assets(self, concept, approved=0, draft=0, kind="misconception"):
        for i in range(approved):
            a = KnowledgeAsset.objects.create(concept=concept, kind=kind, text=f"t{i}")
            a.set_status("approved", self.user_staff)
        for i in range(draft):
            KnowledgeAsset.objects.create(concept=concept, kind=kind, text=f"d{i}")

    def setUp(self):
        self.course = self._make(cards=3)
        self.user.is_staff = True
        self.user.save()
        self.user_staff = self.user
        self.concept = Concept.objects.create(name_en="Supply")

    def test_no_mapped_concept_is_not_run(self):
        self.assertEqual(quota.course_quota(self.course)["status"], "not_run")

    def test_two_approved_pass_and_drafts_do_not_count(self):
        self._map(self.course, self.concept)
        self._assets(self.concept, approved=1, draft=5)
        r = quota.course_quota(self.course)
        self.assertEqual(r["status"], "fail")
        self.assertEqual(r["shortfalls"][0]["have"], 1)
        self._assets(self.concept, approved=1)
        self.assertEqual(quota.course_quota(self.course)["status"], "pass")

    def test_other_kinds_do_not_count(self):
        self._map(self.course, self.concept)
        self._assets(self.concept, approved=3, kind="analogy")
        self.assertEqual(quota.course_quota(self.course)["status"], "fail")

    @override_settings(KB_ASSET_MISCONCEPTION_MIN=1)
    def test_minimum_is_a_setting(self):
        self._map(self.course, self.concept)
        self._assets(self.concept, approved=1)
        self.assertEqual(quota.course_quota(self.course)["status"], "pass")

    @override_settings(KB_ASSET_QUOTA_ENABLED=False)
    def test_gate5_ignores_quota_when_off(self):
        self._map(self.course, self.concept)
        self.assertNotIn("asset_quota", qb.gate_5_pedagogy(self.course)["details"])

    @override_settings(KB_ASSET_QUOTA_ENABLED=True)
    def test_gate5_fails_on_short_quota_when_on(self):
        self._map(self.course, self.concept)
        g = qb.gate_5_pedagogy(self.course)
        self.assertEqual(g["status"], "fail")
        self.assertEqual(g["details"]["asset_quota"]["status"], "fail")
        self._assets(self.concept, approved=2)
        g = qb.gate_5_pedagogy(self.course)
        self.assertNotEqual(g["details"]["asset_quota"]["status"], "fail")

    @override_settings(KB_ASSET_QUOTA_ENABLED=True)
    def test_gate5_unchanged_when_course_maps_no_concept(self):
        g = qb.gate_5_pedagogy(self.course)
        self.assertNotEqual(g["reason"], "a concept has too few approved misconception assets")


class Gate3Tests(CourseFixtureMixin, TestCase):
    def setUp(self):
        self.course = self._make(cards=1, content="original text only")
        src = KnowledgeSource.objects.create(
            title="G", allowed_use="grounding_only", rights_reviewed_at=timezone.now()
        )
        doc = SourceDocument.objects.create(source=src, text=TWENTY, content_hash="g3")
        self.chunk = SourceChunk.objects.create(document=doc, order=0, text=TWENTY, checksum="c")

    def _audit(self, **meta):
        return GenerationAudit.objects.create(
            content_type=ContentType.objects.get_for_model(self.course),
            object_id=self.course.pk, model_id="m", metadata=meta,
        )

    @override_settings(QUALITY_GATE3_ENABLED=False)
    def test_off_is_not_run_even_with_a_copy(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk], kb_overlap_rejected=True)
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "not_run")

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_on_without_audit_or_grounding_is_not_run(self):
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "not_run")
        self._audit(source_ids=[1])
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "not_run")

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_rejected_output_fails(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk], kb_overlap_rejected=True,
                    kb_overlap_chunk_ids=[self.chunk.pk])
        g = qb.gate_3_overlap(self.course)
        self.assertEqual(g["status"], "fail")
        self.assertEqual(g["details"]["chunk_ids"], [self.chunk.pk])

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_clean_cards_pass(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk], kb_overlap_rejected=False)
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "pass")

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_copied_run_in_a_card_fails_at_the_limit_plus_one(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk], kb_overlap_rejected=False)
        card = self.course.cards.first()
        card.content = " ".join(f"word{i}" for i in range(12))
        card.save()
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "pass")
        card.content = " ".join(f"word{i}" for i in range(13))
        card.save()
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "fail")

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_copy_inside_card_details_fails(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk], kb_overlap_rejected=False)
        card = self.course.cards.first()
        card.details = {"explanation": TWENTY}
        card.save()
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "fail")

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_revoked_chunk_is_not_run_and_bad_ids_do_not_crash(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk, "x", True, None])
        self.chunk.is_active = False
        self.chunk.save()
        self.assertEqual(qb.gate_3_overlap(self.course)["status"], "not_run")

    @override_settings(QUALITY_GATE3_ENABLED=True)
    def test_registry_runs_gate3_and_never_passes_overall_from_it_alone(self):
        self._audit(kb_grounding=True, kb_chunk_ids=[self.chunk.pk], kb_overlap_rejected=True)
        out = qb.run_quality_bar(self.course)
        by_no = {g["gate"]: g for g in out["gates"]}
        self.assertEqual(by_no[3]["status"], "fail")
        self.assertEqual(out["overall"], "fail")
