"""P15-S2-T06: public library activation checklist."""
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone

from api.knowledge.activation import run_checks
from api.knowledge.models import KnowledgeSource
from api.knowledge.tests_kb_manager import Base

URL = "/api/v1/knowledge/kb-manager/activation-check/"


def ids(report, ok):
    return {c["id"] for c in report["checks"] if c["ok"] is ok}


class ActivationCheckTests(Base):
    def setUp(self):
        KnowledgeSource.objects.all().delete()  # drop migration-seeded sources

    def good(self, **kw):
        return KnowledgeSource.objects.create(
            title="Good", visibility="citable", allowed_use="grounding_only",
            license="CC BY 4.0", rights_reviewed_at=timezone.now(), **kw,
        )

    def test_empty_library_is_not_ready(self):
        r = run_checks()
        self.assertFalse(r["ready"])
        self.assertIn("has_citable_sources", ids(r, False))

    def test_clean_library_is_ready(self):
        self.good()
        self.assertTrue(run_checks()["ready"])

    def test_each_problem_fails_its_check(self):
        self.good()
        KnowledgeSource.objects.create(title="Int")  # internal, active
        KnowledgeSource.objects.create(
            title="NoReview", visibility="public", license="x")
        KnowledgeSource.objects.create(
            title="Revoked", visibility="public", license="x",
            rights_reviewed_at=timezone.now(), ingestion_revoked_at=timezone.now())
        KnowledgeSource.objects.create(
            title="NoLicense", visibility="public", rights_reviewed_at=timezone.now())
        r = run_checks()
        self.assertEqual(
            ids(r, False),
            {"internal_sources_would_list", "rights_unreviewed", "revoked", "missing_license"},
        )
        self.assertFalse(r["ready"])

    def test_inactive_sources_are_ignored(self):
        self.good()
        KnowledgeSource.objects.create(title="Off", is_active=False)
        self.assertTrue(run_checks()["ready"])

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=False)
    def test_flag_off_is_reported_and_unchanged(self):
        self.good()
        self.assertFalse(run_checks()["flag_enabled"])
        self.assertFalse(run_checks()["flag_enabled"])

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_flag_on_is_reported(self):
        self.assertTrue(run_checks()["flag_enabled"])

    def test_endpoint_staff_only(self):
        for who in (None, self.learner):
            self.assertIn(self.client_for(who).get(URL).status_code, (401, 403))
        r = self.client_for(self.staff).get(URL)
        self.assertEqual(r.status_code, 200)
        self.assertIn("checks", r.json())

    def test_command_fails_then_passes_and_never_writes(self):
        out = StringIO()
        with self.assertRaises(CommandError):
            call_command("check_kb_public_library", stdout=out)
        self.assertIn("[FAIL] has_citable_sources", out.getvalue())
        self.good()
        before = KnowledgeSource.objects.count()
        out = StringIO()
        call_command("check_kb_public_library", stdout=out)
        self.assertIn("Checklist passed", out.getvalue())
        self.assertEqual(KnowledgeSource.objects.count(), before)
