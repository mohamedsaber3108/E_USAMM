"""P19-A2-T1/T2 materials, P19-A5-T1 mailbox per cohort, P19-A5-T2 program templates."""
from datetime import timedelta
from unittest.mock import patch as _patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from api.core.models import GmailAccount
from api.notifications import mail_templates as P20
from api.notifications.models import EmailTemplate
from api.programs import mail_templates, mailbox
from api.programs.models import Cohort, ProgramMaterial
from api.programs.tests_sessions_live import LiveBase, PW, User

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_MATERIALS_ENABLED=True)
V = ProgramMaterial


def unittest_patch(obj, name, value):
    return _patch.object(obj, name, value)


def mk(program, cohort, title, visibility=V.VIS_PUBLISHED, **kw):
    return V.objects.create(program=program, cohort=cohort, title_en=title, title_ar="ع " + title,
                            url="https://example.com/" + title.replace(" ", "-"), visibility=visibility, **kw)


@override_settings(**ON)
class LearnerMaterialsTests(LiveBase):
    def url(self, cohort=None):
        c = cohort or self.ca
        return reverse("programs:cohort-materials-learner", args=[self.program.slug, c.pk])

    def titles(self, user, cohort=None, **kw):
        r = self.api(user).get(self.url(cohort), **kw)
        self.assertEqual(r.status_code, 200, r.content)
        return [m["title"] for m in r.json()["results"]]

    def test_anonymous_401_and_non_member_403(self):
        self.assertEqual(self.api().get(self.url()).status_code, 401)
        self.assertEqual(self.api(self.outsider).get(self.url()).status_code, 403)
        # a cohort that does not exist answers the same as one that is not yours
        bad = reverse("programs:cohort-materials-learner", args=[self.program.slug, 99999])
        self.assertEqual(self.api(self.outsider).get(bad).status_code, 403)

    def test_member_sees_only_learner_visible_rows(self):
        mk(self.program, self.ca, "pub")
        mk(self.program, self.ca, "instr", V.VIS_INSTRUCTOR)
        mk(self.program, self.ca, "internal", V.VIS_INTERNAL)
        mk(self.program, self.cb, "other cohort")
        mk(self.program, None, "shared")
        self.assertEqual(sorted(self.titles(self.learner)), ["pub", "shared"])

    def test_leak_canaries_never_in_payload(self):
        mk(self.program, self.ca, "ok")
        mk(self.program, self.ca, "CANARY-instructor", V.VIS_INSTRUCTOR)
        mk(self.program, self.ca, "CANARY-internal", V.VIS_INTERNAL)
        body = self.api(self.learner).get(self.url()).content.decode()
        self.assertNotIn("CANARY", body)
        self.assertNotIn("visibility", body)
        self.assertNotIn("release_at", body)

    def test_release_rules(self):
        now = timezone.now()
        mk(self.program, self.ca, "later", V.VIS_SCHEDULED, release_at=now + timedelta(hours=1))
        mk(self.program, self.ca, "past", V.VIS_SCHEDULED, release_at=now - timedelta(hours=1))
        mk(self.program, self.ca, "pub-later", release_at=now + timedelta(hours=1))
        future = self.s.__class__.objects.create(program=self.program, cohort=self.ca, order=2, title_en="F",
                                                 starts_at=now + timedelta(days=1))
        mk(self.program, self.ca, "after-session", V.VIS_SCHEDULED, release_session=self.s)
        mk(self.program, self.ca, "after-future", V.VIS_SCHEDULED, release_session=future)
        self.assertEqual(sorted(self.titles(self.learner)), ["after-session", "past"])

    def test_deleted_release_session_keeps_scheduled_hidden_for_learner_not_staff(self):
        sess = self.s.__class__.objects.create(program=self.program, cohort=self.ca, order=3, title_en="Gone",
                                               starts_at=timezone.now() + timedelta(days=2))
        m = mk(self.program, self.ca, "after-gone", V.VIS_SCHEDULED, release_session=sess)
        self.assertEqual(self.titles(self.learner), [])
        sess.delete()
        m.refresh_from_db()
        self.assertIsNone(m.release_session_id)
        self.assertEqual(self.titles(self.learner), [])
        staff_url = reverse("programs:cohort-materials", args=[self.ca.pk])
        r = self.api(self.staff).get(staff_url)
        self.assertEqual([x["title_en"] for x in r.json()["results"]], ["after-gone"])

    def test_learner_list_is_capped(self):
        from api.programs import materials

        for i in range(5):
            mk(self.program, self.ca, f"m{i}", order=i)
        with unittest_patch(materials, "MAX_LEARNER_MATERIALS", 3):
            self.assertEqual(self.titles(self.learner), ["m0", "m1", "m2"])

    def test_non_http_url_never_reaches_learner(self):
        m = mk(self.program, self.ca, "bad")
        V.objects.filter(pk=m.pk).update(url="javascript:alert(1)")
        r = self.api(self.learner).get(self.url())
        self.assertEqual(r.json()["results"][0]["url"], "")

    def test_arabic_title(self):
        mk(self.program, self.ca, "pub")
        self.assertEqual(self.titles(self.learner, **{"HTTP_ACCEPT_LANGUAGE": "ar"}), ["ع pub"])

    def test_dropped_learner_loses_access(self):
        self.learner.program_enrollments.update(status="dropped")
        self.assertEqual(self.api(self.learner).get(self.url()).status_code, 403)

    def test_flag_off_404_only_after_permission_check(self):
        with override_settings(PROGRAMS_MATERIALS_ENABLED=False):
            self.assertEqual(self.api().get(self.url()).status_code, 401)
            self.assertEqual(self.api(self.outsider).get(self.url()).status_code, 403)
            self.assertEqual(self.api(self.learner).get(self.url()).status_code, 404)
            self.assertEqual(self.api(self.staff).get(self.url()).status_code, 404)

    def test_flag_default_is_off(self):
        from api.programs.flags import materials_enabled

        with override_settings(PROGRAMS_MATERIALS_ENABLED=None):
            self.assertFalse(materials_enabled())


@override_settings(**ON)
class StaffMaterialsTests(LiveBase):
    def list_url(self, cohort=None):
        return reverse("programs:cohort-materials", args=[(cohort or self.ca).pk])

    def body(self, **kw):
        return {"title_en": "Deck", "url": "https://example.com/d", **kw}

    def test_permissions(self):
        self.assertEqual(self.api().get(self.list_url()).status_code, 401)
        self.assertEqual(self.api(self.learner).get(self.list_url()).status_code, 403)
        self.assertEqual(self.api(self.learner).post(self.list_url(), self.body(), format="json").status_code, 403)
        # an instructor of another cohort has no role here
        self.assertEqual(self.api(self.instr).get(self.list_url(self.cb)).status_code, 403)

    def test_instructor_reads_all_but_cannot_write(self):
        mk(self.program, self.ca, "internal", V.VIS_INTERNAL)
        r = self.api(self.instr).get(self.list_url())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()["results"]), 1)
        self.assertEqual(self.api(self.instr).post(self.list_url(), self.body(), format="json").status_code, 403)

    def test_flag_off_404_for_staff(self):
        with override_settings(PROGRAMS_MATERIALS_ENABLED=False):
            self.assertEqual(self.api(self.staff).get(self.list_url()).status_code, 404)
            self.assertEqual(self.api(self.learner).get(self.list_url()).status_code, 403)

    def test_create_defaults_to_internal_and_patch(self):
        c = self.api(self.staff)
        r = c.post(self.list_url(), self.body(), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["visibility"], "internal")
        m = V.objects.get()
        self.assertEqual((m.cohort_id, m.program_id), (self.ca.pk, self.program.pk))
        r = c.patch(reverse("programs:cohort-material", args=[self.ca.pk, m.pk]), {"visibility": "published"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.api(self.learner).get(
            reverse("programs:cohort-materials-learner", args=[self.program.slug, self.ca.pk])).json()["results"][0]["title"], "Deck")

    def test_validation(self):
        c = self.api(self.staff)
        for bad in (self.body(url="javascript:alert(1)"), self.body(visibility="scheduled"), self.body(visibility="nope")):
            self.assertEqual(c.post(self.list_url(), bad, format="json").status_code, 400, bad)
        # a release session of another program is refused
        other = self.program.__class__.objects.create(slug="o", title_en="O")
        sess = self.s.__class__.objects.create(program=other, order=1, title_en="X")
        r = c.post(self.list_url(), self.body(visibility="scheduled", release_session=sess.pk), format="json")
        self.assertEqual(r.status_code, 400)

    def test_cannot_patch_another_cohorts_row(self):
        m = mk(self.program, self.cb, "b")
        r = self.api(self.staff).patch(reverse("programs:cohort-material", args=[self.ca.pk, m.pk]), {"order": 3}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_release_session_of_another_cohort_refused_en_and_ar(self):
        foreign = self.s.__class__.objects.create(program=self.program, cohort=self.cb, order=9, title_en="B")
        body = self.body(visibility="scheduled", release_session=foreign.pk)
        c = self.api(self.staff)
        r = c.post(self.list_url(), body, format="json")
        self.assertEqual(r.status_code, 400, r.content)
        self.assertEqual(r.json()["code"], "release_session_other_cohort")
        self.assertEqual(r.json()["detail"], "The session belongs to another cohort.")
        r = c.post(self.list_url(), body, format="json", HTTP_ACCEPT_LANGUAGE="ar")
        self.assertEqual(r.json()["detail"], r.json()["detail_ar"])
        self.assertIn("دفعة", r.json()["detail_ar"])
        self.assertEqual(V.objects.count(), 0)
        # the model refuses it too, whatever the writer
        with self.assertRaises(ValidationError):
            V.objects.create(program=self.program, cohort=self.ca, title_en="x", url="https://e.com",
                             visibility="scheduled", release_session=foreign)

    def test_cancelled_release_session_hides_from_learner_not_staff(self):
        sess = self.s.__class__.objects.create(program=self.program, cohort=self.ca, order=8, title_en="C",
                                               starts_at=timezone.now() - timedelta(days=1))
        mk(self.program, self.ca, "after-c", V.VIS_SCHEDULED, release_session=sess)
        url = reverse("programs:cohort-materials-learner", args=[self.program.slug, self.ca.pk])
        self.assertEqual(len(self.api(self.learner).get(url).json()["results"]), 1)
        sess.is_cancelled = True
        sess.save()
        self.assertEqual(self.api(self.learner).get(url).json()["results"], [])
        r = self.api(self.staff).get(self.list_url())
        self.assertEqual(len(r.json()["results"]), 1)

    def test_model_clean(self):
        m = V(program=self.program, cohort=self.cb, title_en="x", url="https://e.com", visibility="scheduled")
        with self.assertRaises(ValidationError):
            m.clean()


class MailboxTests(LiveBase):
    def box(self, email, **kw):
        return GmailAccount.objects.create(name=email, email=email, **kw)

    def test_cohort_then_program_then_none(self):
        a, b = self.box("a@t.com"), self.box("b@t.com")
        self.assertIsNone(mailbox.mailbox_for_cohort(self.ca))
        self.program.default_mailbox = b
        self.program.save()
        self.assertEqual(mailbox.mailbox_for_cohort(Cohort.objects.get(pk=self.ca.pk)), b)
        self.ca.default_mailbox = a
        self.ca.save()
        self.assertEqual(mailbox.mailbox_for_cohort(Cohort.objects.get(pk=self.ca.pk)), a)
        self.assertEqual(mailbox.mailbox_for_cohort(Cohort.objects.get(pk=self.cb.pk)), b)

    def test_inactive_or_paused_box_is_skipped(self):
        a = self.box("a@t.com", is_active=False)
        b = self.box("b@t.com", paused_until=timezone.now() + timedelta(hours=1))
        self.ca.default_mailbox, self.program.default_mailbox = a, b
        self.ca.save()
        self.program.save()
        self.assertIsNone(mailbox.mailbox_for_cohort(Cohort.objects.get(pk=self.ca.pk)))
        self.assertIsNone(mailbox.adapter_for_cohort(Cohort.objects.get(pk=self.ca.pk)))

    def test_adapter_comes_from_the_p20_registry(self):
        a = self.box("a@t.com", provider="smtp")
        self.ca.default_mailbox = a
        self.ca.save()
        adapter = mailbox.adapter_for_cohort(Cohort.objects.get(pk=self.ca.pk))
        self.assertEqual(adapter.mailbox.pk, a.pk)

    def test_deleting_a_mailbox_keeps_the_cohort(self):
        a = self.box("a@t.com")
        self.ca.default_mailbox = a
        self.ca.save()
        a.delete()
        self.assertIsNone(Cohort.objects.get(pk=self.ca.pk).default_mailbox)


class ProgramTemplateTests(TestCase):
    def test_seed_is_idempotent_and_keeps_owner_edits(self):
        self.assertEqual(mail_templates.seed(EmailTemplate), 10)
        EmailTemplate.objects.filter(key="program_cohort_welcome").update(subject_en="Edited {{ first_name }}")
        self.assertEqual(mail_templates.seed(EmailTemplate), 0)
        self.assertEqual(EmailTemplate.objects.get(key="program_cohort_welcome").subject_en, "Edited {{ first_name }}")

    def test_every_template_has_both_languages_and_valid_slots(self):
        mail_templates.seed(EmailTemplate)
        for tpl in EmailTemplate.objects.filter(key__startswith="program_"):
            P20.validate_template(tpl)

    def test_preview_en_and_ar_fill_every_slot(self):
        mail_templates.seed(EmailTemplate)
        for key in mail_templates.TEMPLATES:
            for lang in ("en", "ar"):
                subject, html, text = mail_templates.preview(key, lang)
                self.assertNotIn("{{", subject + html)
        subject, html, _ = mail_templates.preview("program_session_reminder", "ar")
        self.assertIn("Session 3", subject)
        self.assertIn("تبدأ", html)

    def test_preview_escapes_values_and_blocks_foreign_keys(self):
        mail_templates.seed(EmailTemplate)
        _, html, _ = mail_templates.preview("program_cohort_welcome", "en", {"first_name": "<script>x</script>"})
        self.assertNotIn("<script>", html)
        self.assertIsNone(mail_templates.preview("inactive_7d", "en"))
        self.assertIsNone(mail_templates.preview("program_missing", "en"))

    def test_unknown_slot_still_refused(self):
        with self.assertRaises(ValidationError):
            P20.render_text("{{ user.password }}", {})

    def test_command_seeds_and_previews(self):
        from io import StringIO

        out = StringIO()
        call_command("seed_program_templates", stdout=out)
        self.assertIn("Created 10", out.getvalue())
        out = StringIO()
        call_command("seed_program_templates", preview="program_cohort_welcome", lang="ar", stdout=out)
        self.assertIn("مرحباً", out.getvalue())
