"""P19-A8: session fields, staff session API, checklist, attendance, rotating QR check-in, survey."""
from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.programs import checkin
from api.programs.models import (
    Cohort,
    CohortMember,
    ProgramEnrollment,
    ProgramSession,
    SessionAttendance,
)
from api.programs.tests import Base, User
from api.programs.throttles import CheckinThrottle

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True)
PW = "Str0ng-Test-Pass!42"


class LiveBase(Base):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.program.status = "published"
        self.program.access_mode = "free"
        self.program.save()
        self.ca = Cohort.objects.create(program=self.program, name="A", status="running")
        self.cb = Cohort.objects.create(program=self.program, name="B", status="running")
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.instr = User.objects.create_user(email="i@t.com", password=PW)
        CohortMember.objects.create(cohort=self.ca, user=self.instr, role="instructor")
        self.learner = self.user  # enrolled in A
        ProgramEnrollment.objects.create(user=self.learner, program=self.program, cohort=self.ca)
        self.outsider = self.other  # enrolled in B only
        ProgramEnrollment.objects.create(user=self.outsider, program=self.program, cohort=self.cb)
        self.s = ProgramSession.objects.create(
            program=self.program, cohort=self.ca, order=1, title_en="S1", is_published=True,
            starts_at=timezone.now(), duration_minutes=60,
        )

    def api(self, user=None):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return c

    def sessions_url(self, cohort=None):
        return reverse("programs:cohort-sessions", args=[(cohort or self.ca).pk])

    def sub(self, name, session=None, cohort=None):
        return reverse(f"programs:cohort-session-{name}", args=[(cohort or self.ca).pk, (session or self.s).pk])

    def checkin_url(self, session=None):
        return reverse("programs:session-checkin", args=[(session or self.s).pk])


@override_settings(**ON)
class SessionApiTests(LiveBase):
    def test_new_fields_and_defaults(self):
        s = ProgramSession.objects.create(program=self.program, order=9, title_en="x")
        self.assertEqual((s.mode, s.location, s.recording_url), ("online", "", ""))

    def test_staff_creates_session_in_cohort_with_audit(self):
        r = self.api(self.staff).post(
            self.sessions_url(),
            {"order": 2, "title_en": "S2", "mode": "hybrid", "location": "Room 4",
             "recording_url": "https://rec.example.com/1"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data["cohort"], self.ca.pk)
        self.assertEqual(r.data["program"], self.program.pk)
        self.assertEqual(r.data["mode"], "hybrid")
        self.assertTrue(AdminAuditLog.objects.filter(model_name="ProgramSession", action="create").exists())

    def test_cohort_and_program_in_body_are_ignored(self):
        r = self.api(self.staff).post(
            self.sessions_url(), {"order": 2, "title_en": "S2", "cohort": self.cb.pk}, format="json")
        self.assertEqual(r.data["cohort"], self.ca.pk)

    def test_bad_values_rejected(self):
        c = self.api(self.staff)
        for body in (
            {"order": 3, "title_en": "x", "mode": "teleport"},
            {"order": 3, "title_en": "x", "recording_url": "javascript:alert(1)"},
            {"order": 3, "title_en": "x", "duration_minutes": 0},
            {"order": 3, "title_en": ""},
            {"order": 3, "title_en": "x", "materials": [{"title_en": "a", "url": "ftp://x"}]},
        ):
            self.assertEqual(c.post(self.sessions_url(), body, format="json").status_code, 400, body)

    def test_duplicate_order_is_409(self):
        r = self.api(self.staff).post(self.sessions_url(), {"order": 1, "title_en": "dup"}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_list_is_cohort_scoped(self):
        ProgramSession.objects.create(program=self.program, cohort=self.cb, order=1, title_en="B1")
        rows = self.api(self.staff).get(self.sessions_url()).data["results"]
        self.assertEqual([r["title_en"] for r in rows], ["S1"])

    def test_session_of_another_cohort_is_404_in_this_cohort_url(self):
        other = ProgramSession.objects.create(program=self.program, cohort=self.cb, order=1, title_en="B1")
        c = self.api(self.staff)
        self.assertEqual(c.get(self.sub("qr", other)).status_code, 404)
        self.assertEqual(c.patch(self.sub("qr", other).replace("qr/", ""), {"title_en": "z"}, format="json").status_code, 404)

    def test_patch_and_delete(self):
        c = self.api(self.staff)
        url = reverse("programs:cohort-session", args=[self.ca.pk, self.s.pk])
        self.assertEqual(c.patch(url, {"location": "Hall"}, format="json").data["location"], "Hall")
        SessionAttendance.objects.create(session=self.s, user=self.learner)
        self.assertEqual(c.delete(url).status_code, 409)
        SessionAttendance.objects.all().delete()
        self.assertEqual(c.delete(url).status_code, 204)

    def test_instructor_can_read_not_write_sessions(self):
        c = self.api(self.instr)
        self.assertEqual(c.get(self.sessions_url()).status_code, 200)
        self.assertEqual(c.post(self.sessions_url(), {"order": 5, "title_en": "x"}, format="json").status_code, 403)
        url = reverse("programs:cohort-session", args=[self.ca.pk, self.s.pk])
        self.assertEqual(c.patch(url, {"title_en": "x"}, format="json").status_code, 403)
        self.assertEqual(c.delete(url).status_code, 403)

    def test_instructor_of_another_cohort_is_refused(self):
        self.assertEqual(self.api(self.instr).get(self.sessions_url(self.cb)).status_code, 403)

    def test_learner_and_anonymous_are_refused_on_every_staff_route(self):
        urls = [self.sessions_url()] + [self.sub(n) for n in ("checklist", "qr", "attendance", "survey")]
        urls.append(reverse("programs:cohort-session", args=[self.ca.pk, self.s.pk]))
        for url in urls:
            self.assertEqual(self.api().get(url).status_code, 401, url)
            self.assertEqual(self.api(self.learner).get(url).status_code, 403, url)
            self.assertEqual(self.api(self.learner).post(url, {}, format="json").status_code in (403, 405), True)
        self.assertEqual(self.api().post(self.sessions_url(), {}, format="json").status_code, 401)

    def test_learner_view_shows_mode_location_and_recording_to_enrolled_only(self):
        ProgramSession.objects.filter(pk=self.s.pk).update(
            mode="in_person", location="Hall", recording_url="https://rec.example.com/1")
        url = reverse("programs:sessions", args=[self.program.slug])
        row = self.api(self.learner).get(url).data["results"][0]
        self.assertEqual((row["mode"], row["location"]), ("in_person", "Hall"))
        self.assertEqual(row["recording_url"], "https://rec.example.com/1")
        anon = self.api().get(url).data["results"]
        self.assertEqual(anon, [])  # a cohort session is hidden from non-members
        shared = ProgramSession.objects.create(program=self.program, order=7, title_en="Shared", is_published=True,
                                               recording_url="https://rec.example.com/2")
        row = self.api().get(url).data["results"][0]
        self.assertNotIn("recording_url", row)
        self.assertEqual(shared.mode, "online")


class FlagOffTests(LiveBase):
    def test_flag_off_is_404_for_staff_after_the_permission_check(self):
        self.assertEqual(self.api(self.staff).get(self.sessions_url()).status_code, 404)
        self.assertEqual(self.api().get(self.sessions_url()).status_code, 401)
        self.assertEqual(self.api(self.learner).get(self.sessions_url()).status_code, 403)
        self.assertEqual(self.api(self.learner).post(self.checkin_url(), {"token": "1.x"}, format="json").status_code, 404)
        self.assertEqual(self.api().post(self.checkin_url(), {}, format="json").status_code, 401)


@override_settings(**ON)
class ChecklistTests(LiveBase):
    def test_three_keys_default_false_then_toggle(self):
        c = self.api(self.instr)
        rows = c.get(self.sub("checklist")).data["results"]
        self.assertEqual([r["key"] for r in rows], ["kit_reviewed", "materials_released", "link_tested"])
        self.assertFalse(any(r["done"] for r in rows))
        r = c.patch(self.sub("checklist"), {"kit_reviewed": True}, format="json")
        self.assertTrue(r.data["results"][0]["done"])
        r = c.patch(self.sub("checklist"), {"kit_reviewed": False}, format="json")
        self.assertFalse(r.data["results"][0]["done"])

    def test_unknown_key_or_non_bool_is_400(self):
        c = self.api(self.staff)
        self.assertEqual(c.patch(self.sub("checklist"), {"nope": True}, format="json").status_code, 400)
        self.assertEqual(c.patch(self.sub("checklist"), {"kit_reviewed": "yes"}, format="json").status_code, 400)


@override_settings(**ON)
class QrTests(LiveBase):
    def token(self, session=None):
        return self.api(self.staff).get(self.sub("qr", session)).data["token"]

    def test_staff_gets_a_token_and_it_is_not_cached(self):
        r = self.api(self.instr).get(self.sub("qr"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Cache-Control"], "no-store")
        self.assertLessEqual(r.data["rotates_in"], checkin.STEP)

    def test_member_checks_in_once(self):
        t = self.token()
        c = self.api(self.learner)
        r = c.post(self.checkin_url(), {"token": t}, format="json")
        self.assertEqual((r.status_code, r.data["already_checked_in"]), (201, False))
        r = c.post(self.checkin_url(), {"token": t}, format="json")
        self.assertEqual((r.status_code, r.data["already_checked_in"]), (200, True))
        self.assertEqual(SessionAttendance.objects.filter(session=self.s).count(), 1)

    def test_token_rotates_and_expires(self):
        with patch("api.programs.checkin._now", return_value=1_000_000.0):
            old = checkin.make_token(self.s.pk)
            self.assertTrue(checkin.check_token(self.s.pk, old))
        with patch("api.programs.checkin._now", return_value=1_000_000.0 + checkin.STEP):
            self.assertNotEqual(checkin.make_token(self.s.pk), old)
            self.assertTrue(checkin.check_token(self.s.pk, old))  # previous window, grace
        with patch("api.programs.checkin._now", return_value=1_000_000.0 + 2 * checkin.STEP):
            self.assertFalse(checkin.check_token(self.s.pk, old))

    def test_expired_token_is_refused_by_the_endpoint(self):
        with patch("api.programs.checkin._now", return_value=1_000_000.0):
            old = checkin.make_token(self.s.pk)
        r = self.api(self.learner).post(self.checkin_url(), {"token": old}, format="json")
        self.assertEqual((r.status_code, r.data["code"]), (400, "invalid_token"))
        self.assertFalse(SessionAttendance.objects.exists())

    def test_replay_of_a_token_for_another_session_or_a_future_one_fails(self):
        other = ProgramSession.objects.create(program=self.program, cohort=self.ca, order=2, title_en="S2",
                                              is_published=True)
        self.assertFalse(checkin.check_token(other.pk, self.token()))
        future = f"{checkin._window() + 5}.{checkin._mac(self.s.pk, checkin._window() + 5)}"
        self.assertFalse(checkin.check_token(self.s.pk, future))

    def test_garbage_tokens(self):
        c = self.api(self.learner)
        for bad in (None, "", 5, "a.b", "1.2.3", "9" * 40, {"x": 1}, "-1." + "a" * 32):
            r = c.post(self.checkin_url(), {"token": bad}, format="json")
            self.assertEqual(r.status_code, 400, bad)

    def test_non_member_gets_404_and_no_row(self):
        t = self.token()
        self.assertEqual(self.api(self.outsider).post(self.checkin_url(), {"token": t}, format="json").status_code, 404)
        stranger = User.objects.create_user(email="x@t.com", password=PW)
        self.assertEqual(self.api(stranger).post(self.checkin_url(), {"token": t}, format="json").status_code, 404)
        self.assertFalse(SessionAttendance.objects.exists())

    def test_dropped_learner_is_refused(self):
        ProgramEnrollment.objects.filter(user=self.learner).update(status="dropped")
        r = self.api(self.learner).post(self.checkin_url(), {"token": self.token()}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_unpublished_session_is_404(self):
        ProgramSession.objects.filter(pk=self.s.pk).update(is_published=False)
        r = self.api(self.learner).post(self.checkin_url(), {"token": self.token()}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_outside_the_time_window_is_409(self):
        ProgramSession.objects.filter(pk=self.s.pk).update(starts_at=timezone.now() + timedelta(days=1))
        r = self.api(self.learner).post(self.checkin_url(), {"token": self.token()}, format="json")
        self.assertEqual((r.status_code, r.data["code"]), (409, "session_not_open"))
        ProgramSession.objects.filter(pk=self.s.pk).update(starts_at=timezone.now() - timedelta(days=1))
        r = self.api(self.learner).post(self.checkin_url(), {"token": self.token()}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_scan_corrects_an_absent_mark(self):
        SessionAttendance.objects.create(session=self.s, user=self.learner, status="absent", method="manual")
        r = self.api(self.learner).post(self.checkin_url(), {"token": self.token()}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(SessionAttendance.objects.get().status, "present")

    def test_rate_limit(self):
        with patch.object(CheckinThrottle, "THROTTLE_RATES", {"program_checkin": "2/min"}):
            c = self.api(self.learner)
            codes = [c.post(self.checkin_url(), {"token": "1.x"}, format="json").status_code for _ in range(3)]
        self.assertEqual(codes, [400, 400, 429])


@override_settings(**ON)
class AttendanceTests(LiveBase):
    def test_roll_lists_only_this_cohorts_learners(self):
        r = self.api(self.instr).get(self.sub("attendance"))
        self.assertEqual([x["user"] for x in r.data["results"]], [self.learner.pk])
        self.assertEqual(r.data["present"], 0)

    def test_manual_mark_and_audit(self):
        c = self.api(self.instr)
        r = c.post(self.sub("attendance"), {"user": self.learner.pk, "status": "excused"}, format="json")
        self.assertEqual((r.status_code, r.data["method"]), (200, "manual"))
        self.assertEqual(c.get(self.sub("attendance")).data["results"][0]["status"], "excused")
        self.assertTrue(AdminAuditLog.objects.filter(model_name="SessionAttendance").exists())

    def test_cannot_mark_a_learner_of_another_cohort(self):
        r = self.api(self.staff).post(self.sub("attendance"), {"user": self.outsider.pk, "status": "present"},
                                      format="json")
        self.assertEqual(r.status_code, 404)
        self.assertFalse(SessionAttendance.objects.exists())

    def test_bad_body(self):
        c = self.api(self.staff)
        for body in ({}, {"user": "1", "status": "present"}, {"user": self.learner.pk, "status": "late"}):
            self.assertEqual(c.post(self.sub("attendance"), body, format="json").status_code, 400)


@override_settings(**ON)
class SurveyTests(LiveBase):
    def url(self, session=None):
        return reverse("programs:session-survey", args=[(session or self.s).pk])

    BODY = {"q1": 5, "q2": 4, "q3": 3, "comment": "good"}

    def attend(self, user=None):
        SessionAttendance.objects.create(session=self.s, user=user or self.learner)

    def test_needs_attendance(self):
        r = self.api(self.learner).post(self.url(), self.BODY, format="json")
        self.assertEqual((r.status_code, r.data["code"]), (403, "not_attended"))

    def test_submit_once_and_staff_sees_aggregate_without_names(self):
        self.attend()
        c = self.api(self.learner)
        self.assertEqual(c.post(self.url(), self.BODY, format="json").status_code, 201)
        self.assertEqual(c.post(self.url(), self.BODY, format="json").status_code, 409)
        r = self.api(self.instr).get(self.sub("survey"))
        self.assertEqual(r.data["count"], 1)
        self.assertEqual(r.data["averages"], {"q1": 5.0, "q2": 4.0, "q3": 3.0})
        self.assertEqual(r.data["comments"], ["good"])
        self.assertNotIn(self.learner.email, str(r.data))

    def test_validation(self):
        self.attend()
        c = self.api(self.learner)
        for body in ({"q1": 0, "q2": 1, "q3": 1}, {"q1": 6, "q2": 1, "q3": 1}, {"q1": True, "q2": 1, "q3": 1},
                     {"q1": "3", "q2": 1, "q3": 1}, {"q1": 1, "q2": 1}, {"q1": 1, "q2": 1, "q3": 1, "comment": "x" * 1001}):
            self.assertEqual(c.post(self.url(), body, format="json").status_code, 400, body)

    def test_other_cohort_learner_gets_404(self):
        self.assertEqual(self.api(self.outsider).post(self.url(), self.BODY, format="json").status_code, 404)

    def test_survey_results_are_cohort_isolated(self):
        self.assertEqual(self.api(self.instr).get(self.sub("survey", cohort=self.cb)).status_code, 403)
