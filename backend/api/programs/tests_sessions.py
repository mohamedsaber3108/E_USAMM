"""P10-S2-T06: ProgramSession model, validation, learner API (flag ON and OFF), admin CRUD."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.programs.models import ProgramEnrollment, ProgramSession
from api.programs.sessions import validate_link_list
from api.programs.tests import Base

BASE = "/api/v1/programs/"
User = get_user_model()
GOOD = [{"title_en": "Read this", "title_ar": "اقرأ هذا", "url": "https://example.com/a"}]


class SessionModelTests(Base):
    def make(self, **kw):
        kw.setdefault("program", self.program)
        kw.setdefault("order", 1)
        kw.setdefault("title_en", "Kickoff")
        return ProgramSession.objects.create(**kw)

    def test_defaults_and_unpublished(self):
        s = self.make()
        self.assertFalse(s.is_published)
        self.assertEqual((s.prework_links, s.materials, s.duration_minutes), ([], [], 60))

    def test_order_unique_per_program(self):
        self.make()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make()

    def test_en_ar_titles(self):
        s = self.make(title_ar="الانطلاق", description_en="d", description_ar="وصف")
        self.assertEqual(s.title_for("ar"), "الانطلاق")
        self.assertEqual(s.title_for("en"), "Kickoff")
        self.assertEqual(s.description_for("ar-EG"), "وصف")
        s2 = self.make(order=2, title_en="Two")
        self.assertEqual(s2.title_for("ar"), "Two")

    def test_deleted_with_program_only(self):
        self.make()
        self.program.delete()
        self.assertEqual(ProgramSession.objects.count(), 0)

    def test_link_validation(self):
        validate_link_list(GOOD)
        validate_link_list([])
        validate_link_list(None)
        bad = [
            "x",
            ["x"],
            [{"title_en": "a", "url": "javascript:alert(1)"}],
            [{"title_en": "a", "url": "ftp://x.com/f"}],
            [{"title_en": "a", "url": "https://"}],
            [{"title_en": "", "url": "https://x.com"}],
            [{"title_en": "a", "url": "https://x.com", "extra": 1}],
            [{"title_en": "a", "url": 5}],
            [GOOD[0]] * 21,
        ]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_link_list(value)

    def test_full_clean_rejects_bad_join_url_and_links(self):
        s = ProgramSession(program=self.program, order=1, title_en="T", join_url="javascript:alert(1)")
        with self.assertRaises(ValidationError):
            s.full_clean()
        s = ProgramSession(program=self.program, order=1, title_en="T", materials=[{"title_en": "a", "url": "data:x"}])
        with self.assertRaises(ValidationError):
            s.full_clean()
        ProgramSession(program=self.program, order=1, title_en="T", join_url="https://meet.example.com/x",
                       prework_links=GOOD, materials=GOOD).full_clean()


class SessionApiTests(Base):
    def setUp(self):
        super().setUp()
        self.program.status = "published"
        self.program.access_mode = "free"
        self.program.save()
        self.s1 = ProgramSession.objects.create(
            program=self.program, order=1, title_en="Kickoff", title_ar="الانطلاق", is_published=True,
            starts_at=timezone.now(), join_url="https://meet.example.com/x",
            prework_links=GOOD, materials=[{"title_en": "Slides", "url": "https://example.com/s"}],
        )
        ProgramSession.objects.create(program=self.program, order=2, title_en="Hidden draft", is_published=False)
        self.client = APIClient()

    @override_settings(PROGRAMS_ENABLED=False)
    def test_flag_off_is_404(self):
        self.assertEqual(self.client.get(BASE + "p1/sessions/").status_code, 404)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_anonymous_sees_schedule_but_no_links(self):
        body = self.client.get(BASE + "p1/sessions/").json()
        self.assertEqual(len(body["results"]), 1)
        row = body["results"][0]
        self.assertEqual(row["title"], "Kickoff")
        self.assertFalse(row["links_visible"])
        for key in ("join_url", "prework", "materials"):
            self.assertNotIn(key, row)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_signed_in_but_not_enrolled_sees_no_links(self):
        self.client.force_authenticate(self.other)
        row = self.client.get(BASE + "p1/sessions/").json()["results"][0]
        self.assertNotIn("join_url", row)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_enrolled_sees_links_in_arabic_and_english(self):
        ProgramEnrollment.objects.create(user=self.user, program=self.program)
        self.client.force_authenticate(self.user)
        row = self.client.get(BASE + "p1/sessions/").json()["results"][0]
        self.assertTrue(row["links_visible"])
        self.assertEqual(row["join_url"], "https://meet.example.com/x")
        self.assertEqual(row["prework"][0]["title"], "Read this")
        self.assertEqual(row["materials"][0]["url"], "https://example.com/s")
        ar = self.client.get(BASE + "p1/sessions/?lang=ar").json()["results"][0]
        self.assertEqual(ar["title"], "الانطلاق")
        self.assertEqual(ar["prework"][0]["title"], "اقرأ هذا")

    @override_settings(PROGRAMS_ENABLED=True)
    def test_dropped_enrollment_loses_links(self):
        ProgramEnrollment.objects.create(user=self.user, program=self.program, status="dropped")
        self.client.force_authenticate(self.user)
        row = self.client.get(BASE + "p1/sessions/").json()["results"][0]
        self.assertNotIn("join_url", row)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_draft_program_is_404(self):
        self.program.status = "draft"
        self.program.save()
        self.assertEqual(self.client.get(BASE + "p1/sessions/").status_code, 404)

    @override_settings(PROGRAMS_ENABLED=True)
    def test_write_methods_not_allowed(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post(BASE + "p1/sessions/", {}).status_code, 405)


class SessionAdminTests(Base):
    def test_staff_crud_in_admin(self):
        staff = User.objects.create_user(email="s@t.com", password="Str0ng-Test-Pass!42", is_staff=True, is_superuser=True)
        self.client.force_login(staff)
        s = ProgramSession.objects.create(program=self.program, order=1, title_en="K")
        for url in ("/django-admin/programs/programsession/", "/django-admin/programs/programsession/add/",
                    f"/django-admin/programs/programsession/{s.pk}/change/"):
            self.assertEqual(self.client.get(url, follow=True).status_code, 200, url)
        res = self.client.post(
            "/django-admin/programs/programsession/add/",
            {"program": self.program.pk, "order": 2, "title_en": "Second", "title_ar": "الثانية",
             "description_en": "", "description_ar": "", "duration_minutes": 45, "join_url": "",
             "prework_links": "[]", "materials": "[]", "is_published": "on", "mode": "online"},
        )
        self.assertEqual(res.status_code, 302)
        self.assertEqual(ProgramSession.objects.get(order=2).title_ar, "الثانية")
        self.client.post(f"/django-admin/programs/programsession/{s.pk}/delete/", {"post": "yes"})
        self.assertFalse(ProgramSession.objects.filter(pk=s.pk).exists())

    def test_learner_cannot_open_session_admin(self):
        self.client.force_login(self.user)
        self.assertNotEqual(self.client.get("/django-admin/programs/programsession/").status_code, 200)
