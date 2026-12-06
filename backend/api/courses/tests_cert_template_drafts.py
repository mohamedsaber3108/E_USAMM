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

    def _run_action(self, name, queryset):
        from unittest import mock

        from django.contrib import admin
        from django.test import RequestFactory

        ma = admin.site._registry[CertificateTemplate]
        with mock.patch.object(ma, "message_user") as msg:
            getattr(ma, name)(RequestFactory().post("/"), queryset)
        return msg

    def test_admin_set_default_on_draft_changes_nothing(self):
        old = CertificateTemplate.objects.create(name="A", is_default=True)
        d = CertificateTemplate.objects.create(name="D", status="draft")
        msg = self._run_action(
            "set_as_default", CertificateTemplate.objects.filter(pk=d.pk)
        )
        old.refresh_from_db()
        d.refresh_from_db()
        self.assertTrue(old.is_default)
        self.assertFalse(d.is_default)
        self.assertFalse(d.is_active)
        self.assertEqual(msg.call_args.kwargs.get("level"), "ERROR")

    def test_admin_set_default_on_retired_changes_nothing(self):
        old = CertificateTemplate.objects.create(name="A", is_default=True)
        r = CertificateTemplate.objects.create(name="R", status="retired")
        self._run_action(
            "set_as_default", CertificateTemplate.objects.filter(pk=r.pk)
        )
        old.refresh_from_db()
        r.refresh_from_db()
        self.assertTrue(old.is_default)
        self.assertFalse(r.is_default)

    def test_admin_set_default_on_approved_works(self):
        old = CertificateTemplate.objects.create(name="A", is_default=True)
        new = CertificateTemplate.objects.create(name="B")
        self._run_action(
            "set_as_default", CertificateTemplate.objects.filter(pk=new.pk)
        )
        old.refresh_from_db()
        new.refresh_from_db()
        self.assertFalse(old.is_default)
        self.assertTrue(new.is_default)

    def test_admin_activate_on_draft_changes_nothing(self):
        d = CertificateTemplate.objects.create(name="D", status="draft")
        self._run_action("activate_templates", CertificateTemplate.objects.filter(pk=d.pk))
        d.refresh_from_db()
        self.assertFalse(d.is_active)

    def test_admin_form_save_of_retired_row_cannot_be_default(self):
        from django.contrib import admin
        from django.test import RequestFactory

        r = CertificateTemplate.objects.create(name="R", status="retired")
        r.is_default = True
        r.is_active = True
        admin.site._registry[CertificateTemplate].save_model(
            RequestFactory().post("/"), r, None, True
        )
        r.refresh_from_db()
        self.assertFalse(r.is_default)
        self.assertFalse(r.is_active)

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
