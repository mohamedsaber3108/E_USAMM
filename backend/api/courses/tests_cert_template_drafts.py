"""P08 T9: CertificateTemplate status/version/AR fields; drafts never serve."""

from django.urls import reverse
from django.utils import timezone

from api.courses.models import Certificate, CertificateTemplate
from api.courses.tests_journey_models import JourneyModelsBase


class CertificateTemplateDraftTests(JourneyModelsBase):
    def test_defaults_for_existing_style_rows(self):
        t = CertificateTemplate.objects.create(name="A", is_default=True)
        self.assertEqual(
            (t.status, t.version, t.title_ar, t.message_ar), ("approved", 1, "", "")
        )
        self.assertTrue(t.is_active)
        self.assertEqual(CertificateTemplate.get_default(), t)

    def test_draft_save_forces_inactive_and_not_default(self):
        d = CertificateTemplate.objects.create(
            name="D", status="draft", is_active=True, is_default=True
        )
        d.refresh_from_db()
        self.assertFalse(d.is_active)
        self.assertFalse(d.is_default)

    def test_draft_does_not_unset_existing_default(self):
        a = CertificateTemplate.objects.create(name="A", is_default=True)
        CertificateTemplate.objects.create(name="D", status="draft", is_default=True)
        a.refresh_from_db()
        self.assertTrue(a.is_default)

    def test_get_default_never_returns_draft_or_retired(self):
        CertificateTemplate.objects.create(name="D", status="draft")
        r = CertificateTemplate.objects.create(name="R", status="retired")
        self.assertIsNone(CertificateTemplate.get_default())
        CertificateTemplate.objects.filter(pk=r.pk).update(is_default=True)
        self.assertIsNone(CertificateTemplate.get_default())
        a = CertificateTemplate.objects.create(name="A")
        self.assertEqual(CertificateTemplate.get_default(), a)

    def test_existing_certificate_and_verify_view_unchanged(self):
        t = CertificateTemplate.objects.create(name="A", is_default=True)
        cert = Certificate.objects.create(
            user=self.teacher, course=self.course, template=t,
            completion_date=timezone.now(),
        )
        t.status = "draft"
        t.save()
        cert.refresh_from_db()
        self.assertEqual(cert.template_id, t.id)
        url = reverse("verify-certificate", args=[cert.verification_code])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["verified"])
