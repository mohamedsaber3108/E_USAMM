"""P16 T3: the publish gate result is stored on the latest GenerationAudit."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.knowledge.models import GenerationAudit
from services.knowledge_service import record_quality_result
from services.quality_assurance_service import get_quality_assurance_service
from services.tests.test_publish_gate_p16 import PublishGateP16Test, make_reviewer

PEER_MSG = "requires peer review"


class RecordQualityResultTest(TestCase):
    # Reuse the course and audit builders of the P16 gate tests.
    _course = PublishGateP16Test._course
    _audit = PublishGateP16Test._audit

    def setUp(self):
        self.user = get_user_model().objects.create_user(email="t3@example.com", password="x")
        self.reviewer = make_reviewer("t3rev@example.com")
        self.qa = get_quality_assurance_service()
        self.n = 0

    def _reload(self, audit):
        return GenerationAudit.objects.get(pk=audit.pk)

    def test_result_is_written(self):
        course = self._course(36, peer=True)
        audit = self._audit(course)
        result = self.qa.validate_for_publishing(course)
        saved = self._reload(audit)
        block = saved.metadata["quality_bar"]
        self.assertEqual(saved.quality_score, result["quality_score"].total)
        self.assertEqual(block["gate"], "publish_gate")
        self.assertEqual(block["status"], "pass" if result["valid"] else "block")
        self.assertEqual(block["detail"]["blocking_issues"], result["blocking_issues"])
        self.assertEqual(saved.status, "approved")

    def test_block_status_is_recorded(self):
        course = self._course(3)
        audit = self._audit(course, status="pending", reviewer=False, fingerprint=False)
        self.qa.validate_for_publishing(course)
        saved = self._reload(audit)
        self.assertEqual(saved.metadata["quality_bar"]["status"], "block")
        self.assertEqual(saved.status, "pending")  # never auto_approved

    def test_fingerprint_and_signature_are_kept(self):
        course = self._course(36, peer=True)
        audit = self._audit(course)
        before = self._reload(audit).metadata
        self.qa.validate_for_publishing(course)
        after = self._reload(audit).metadata
        self.assertEqual(after["content_fingerprint"], before["content_fingerprint"])
        self.assertEqual(after["content_fingerprint_sig"], before["content_fingerprint_sig"])

    def test_other_metadata_keys_are_kept(self):
        course = self._course(36)
        audit = self._audit(course, fingerprint=False)
        GenerationAudit.objects.filter(pk=audit.pk).update(metadata={"sources": [1, 2]})
        self.qa.validate_for_publishing(course)
        meta = self._reload(audit).metadata
        self.assertEqual(meta["sources"], [1, 2])
        self.assertIn("quality_bar", meta)

    def test_repeated_runs_update_in_place(self):
        course = self._course(36, peer=True)
        audit = self._audit(course)
        self.qa.validate_for_publishing(course)
        self.qa.validate_for_publishing(course)
        self.assertEqual(GenerationAudit.objects.filter(object_id=course.pk).count(), 1)
        self.assertEqual(
            list(self._reload(audit).metadata).count("quality_bar"), 1
        )

    def test_course_without_audit_writes_nothing(self):
        course = self._course(36)
        result = self.qa.validate_for_publishing(course)
        self.assertIn("valid", result)
        self.assertEqual(GenerationAudit.objects.count(), 0)
        self.assertFalse(record_quality_result(course, 50, True, {}))

    def test_only_latest_audit_is_written(self):
        course = self._course(36)
        old = self._audit(course, status="pending", reviewer=False, fingerprint=False)
        new = self._audit(course, status="pending", reviewer=False, fingerprint=False)
        self.qa.validate_for_publishing(course)
        self.assertNotIn("quality_bar", self._reload(old).metadata)
        self.assertIn("quality_bar", self._reload(new).metadata)

    def test_approval_does_not_become_stale_from_the_write(self):
        course = self._course(36, peer=True)
        self._audit(course)
        for _ in range(3):
            issues = " ".join(self.qa.validate_for_publishing(course)["blocking_issues"])
            self.assertNotIn(PEER_MSG, issues)
            self.assertNotIn("content changed since it was approved", issues)

    def test_save_keeps_fingerprint_for_real_approval(self):
        # Approve through save() (the real path), then run the gate: still fresh.
        course = self._course(36, peer=True)
        audit = GenerationAudit.objects.create(
            content_type=self._audit(course, status="pending", reviewer=False).content_type,
            object_id=course.pk, model_id="m", status="pending",
        )
        audit.status = "approved"
        audit.reviewed_by = self.reviewer
        audit.save()
        self.qa.validate_for_publishing(course)
        saved = self._reload(audit)
        self.assertTrue(saved.fingerprint_matches(course))
        self.assertIn("quality_bar", saved.metadata)

    def test_write_error_does_not_change_verdict(self):
        course = self._course(36)
        with patch("services.knowledge_service.record_quality_result", side_effect=RuntimeError("x")):
            result = self.qa.validate_for_publishing(course)
        self.assertIn("valid", result)
