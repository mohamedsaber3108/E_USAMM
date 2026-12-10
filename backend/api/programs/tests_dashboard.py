"""P19-A6-T4 cohort dashboard and instructor view; P10-S2-T14 completion rule keys."""
from datetime import timedelta
from unittest import mock

from django.core.exceptions import ValidationError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from api.programs import learner_state as ls
from api.programs import rules
from api.courses.models import CourseEnrollment
from api.programs.models import (
    ProgramItem,
    AtRiskTask,
    Cohort,
    CohortMember,
    ProgramEnrollment,
    ProgramMaterial,
    ProgramSession,
    SessionAttendance,
)
from api.programs.services import recompute
from api.programs.tests import User
from api.programs.tests_sessions_live import LiveBase, PW

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_DASHBOARD_ENABLED=True)


class DashBase(LiveBase):
    def setUp(self):
        super().setUp()
        # a second learner in A, and a session plus attendance in B, so counts must be per cohort
        self.l2 = User.objects.create_user(email="l2@t.com", password=PW)
        ProgramEnrollment.objects.create(user=self.l2, program=self.program, cohort=self.ca)
        self.sb = ProgramSession.objects.create(
            program=self.program, cohort=self.cb, order=1, title_en="B1", is_published=True,
            starts_at=timezone.now(), duration_minutes=60,
        )
        SessionAttendance.objects.create(session=self.sb, user=self.outsider, status="present")
        SessionAttendance.objects.create(session=self.s, user=self.learner, status="present")

    def url(self, cohort=None):
        return reverse("programs:cohort-dashboard", args=[(cohort or self.ca).pk])


@override_settings(**ON)
class DashboardApiTests(DashBase):
    def test_permission_order(self):
        self.assertEqual(self.api().get(self.url()).status_code, 401)
        self.assertEqual(self.api(self.learner).get(self.url()).status_code, 403)
        self.assertEqual(self.api(self.outsider).get(self.url()).status_code, 403)
        for u in (self.staff, self.instr):
            self.assertEqual(self.api(u).get(self.url()).status_code, 200)

    def test_instructor_of_another_cohort_is_refused(self):
        self.assertEqual(self.api(self.instr).get(self.url(self.cb)).status_code, 403)

    def test_flag_off_is_404_after_auth(self):
        with override_settings(PROGRAMS_DASHBOARD_ENABLED=False):
            self.assertEqual(self.api().get(self.url()).status_code, 401)
            self.assertEqual(self.api(self.learner).get(self.url()).status_code, 403)
            self.assertEqual(self.api(self.staff).get(self.url()).status_code, 404)
            self.assertEqual(self.api(self.instr).get(self.url()).status_code, 404)

    def test_counts_are_per_cohort(self):
        ls.sync_cohort(self.ca)
        ls.sync_cohort(self.cb)
        a = self.api(self.staff).get(self.url(self.ca)).json()
        b = self.api(self.staff).get(self.url(self.cb)).json()
        fa = {r["key"]: r["count"] for r in a["funnel"]}
        fb = {r["key"]: r["count"] for r in b["funnel"]}
        self.assertEqual((fa["enrolled"], fa["attended"]), (2, 1))
        self.assertEqual((fb["enrolled"], fb["attended"]), (1, 1))
        self.assertEqual(sum(r["count"] for r in a["states"]), 2)
        self.assertEqual(sum(r["count"] for r in b["states"]), 1)
        self.assertEqual([r["title_en"] for r in a["attendance"]], ["S1"])
        self.assertEqual([r["title_en"] for r in b["attendance"]], ["B1"])

    def test_heatmap_and_progress(self):
        SessionAttendance.objects.create(session=self.s, user=self.l2, status="excused")
        ProgramEnrollment.objects.filter(user=self.learner, cohort=self.ca).update(progress_percentage=60)
        d = self.api(self.staff).get(self.url()).json()
        row = d["attendance"][0]
        self.assertEqual((row["present"], row["excused"], row["absent"], row["unmarked"], row["rate"]), (1, 1, 0, 0, 50))
        dist = {(r["from"], r["to"]): r["count"] for r in d["progress"]}
        self.assertEqual((dist[(50, 74)], dist[(0, 0)]), (1, 1))
        self.assertEqual(sum(dist.values()), 2)

    def test_dropped_learner_is_not_counted(self):
        ProgramEnrollment.objects.filter(user=self.l2, cohort=self.ca).update(status="dropped")
        d = self.api(self.staff).get(self.url()).json()
        self.assertEqual({r["key"]: r["count"] for r in d["funnel"]}["enrolled"], 1)

    def test_at_risk_has_ids_only_and_per_cohort(self):
        AtRiskTask.objects.create(cohort=self.ca, user=self.learner, reason="inactive")
        AtRiskTask.objects.create(cohort=self.cb, user=self.outsider, reason="missed_sessions")
        AtRiskTask.objects.create(cohort=self.ca, user=self.l2, reason="inactive", status="done")
        d = self.api(self.staff).get(self.url()).json()
        self.assertEqual(d["at_risk"]["open"], 1)
        self.assertEqual(d["at_risk"]["by_reason"], {"inactive": 1})
        self.assertEqual(d["at_risk"]["results"][0]["user"], self.learner.pk)
        self.assertNotIn("@", self.api(self.staff).get(self.url()).content.decode())

    def test_materials_counts_by_visibility(self):
        for vis, cohort in (("published", self.ca), ("internal", None), ("published", self.cb)):
            ProgramMaterial.objects.create(
                program=self.program, cohort=cohort, title_en="m", url="https://x.example.com/a", visibility=vis
            )
        m = self.api(self.staff).get(self.url()).json()["materials"]
        self.assertEqual((m["published"], m["internal"]), (1, 1))

    def test_export_csv(self):
        r = self.api(self.instr).get(reverse("programs:cohort-dashboard-export", args=[self.ca.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        lines = r.content.decode().strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertNotIn("@", r.content.decode())
        self.assertEqual(self.api(self.learner).get(reverse("programs:cohort-dashboard-export", args=[self.ca.pk])).status_code, 403)


    def test_csv_safe_escapes_every_formula_prefix(self):
        from api.programs.dashboard import csv_safe

        for p in ("=", "+", "-", "@", "\t", "\r"):
            self.assertEqual(csv_safe(p + "cmd"), "'" + p + "cmd")
        self.assertEqual(csv_safe("ok"), "ok")
        self.assertEqual(csv_safe(""), "")
        self.assertEqual(csv_safe(-5), -5)

    def test_export_escapes_text_cells(self):
        from api.programs import dashboard

        ProgramEnrollment.objects.filter(user=self.l2, cohort=self.ca).update(status="=HYPERLINK")
        text, truncated = dashboard.export_csv(self.ca)
        self.assertFalse(truncated)
        self.assertIn("'=HYPERLINK", text)

    def test_export_cap_adds_note_and_header(self):
        from api.programs import dashboard

        url = reverse("programs:cohort-dashboard-export", args=[self.ca.pk])
        with mock.patch.object(dashboard, "EXPORT_MAX_ROWS", 1):
            with self.assertLogs("api.programs.dashboard", level="WARNING"):
                r = self.api(self.staff).get(url)
        lines = r.content.decode().strip().splitlines()
        self.assertEqual(len(lines), 3)  # header, one learner, note
        self.assertEqual(lines[-1], "# export cut at 1 rows")
        self.assertEqual(r["X-Export-Truncated"], "1")
        r = self.api(self.staff).get(url)
        self.assertNotIn("X-Export-Truncated", r)

    def test_by_reason_matches_open_beyond_200(self):
        # one open task per (cohort, user, reason), so each row needs its own user
        User.objects.bulk_create([User(email=f"bulk{i}@t.com") for i in range(250)])
        users = list(User.objects.filter(email__startswith="bulk").order_by("id"))
        AtRiskTask.objects.bulk_create(
            [AtRiskTask(cohort=self.ca, user=u, reason="inactive") for u in users[:230]]
            + [AtRiskTask(cohort=self.ca, user=u, reason="missed_sessions") for u in users[230:]]
        )
        d = self.api(self.staff).get(self.url()).json()["at_risk"]
        self.assertEqual(d["open"], 250)
        self.assertEqual(d["by_reason"], {"inactive": 230, "missed_sessions": 20})
        self.assertEqual(len(d["results"]), 200)


@override_settings(**ON)
class InstructorViewTests(DashBase):
    url = property(lambda s: reverse("programs:instructor-cohorts"))

    def test_permissions(self):
        self.assertEqual(self.api().get(self.url).status_code, 401)
        self.assertEqual(self.api(self.learner).get(self.url).status_code, 403)
        self.assertEqual(self.api(self.instr).get(self.url).status_code, 200)
        with override_settings(PROGRAMS_DASHBOARD_ENABLED=False):
            self.assertEqual(self.api(self.learner).get(self.url).status_code, 403)
            self.assertEqual(self.api(self.instr).get(self.url).status_code, 404)

    def test_instructor_sees_only_own_cohorts_with_right_counts(self):
        AtRiskTask.objects.create(cohort=self.ca, user=self.learner, reason="inactive")
        d = self.api(self.instr).get(self.url).json()
        self.assertEqual([c["id"] for c in d["results"]], [self.ca.pk])
        self.assertEqual((d["results"][0]["learners"], d["results"][0]["open_tasks"]), (2, 1))

    def test_assistant_counts_and_staff_sees_all(self):
        CohortMember.objects.create(cohort=self.cb, user=self.instr, role="assistant")
        d = self.api(self.instr).get(self.url).json()
        self.assertEqual({c["id"] for c in d["results"]}, {self.ca.pk, self.cb.pk})
        by = {c["id"]: c["learners"] for c in self.api(self.staff).get(self.url).json()["results"]}
        self.assertEqual((by[self.ca.pk], by[self.cb.pk]), (2, 1))

    def test_learner_role_member_gets_nothing(self):
        CohortMember.objects.create(cohort=self.cb, user=self.learner, role="learner")
        self.assertEqual(self.api(self.learner).get(self.url).status_code, 403)


class RuleKeyTests(DashBase):
    def test_defaults_unchanged(self):
        self.assertEqual(rules.validate_completion_rules({}), {})
        self.assertEqual(rules.validate_completion_rules({"min_required_items": 2}), {"min_required_items": 2})
        self.assertTrue(rules.extra_checks_ok({}, ProgramEnrollment.objects.get(user=self.learner)))

    def test_validator(self):
        ok = {"min_attendance_pct": 80, "require_assignments": True, "require_final_assessment": False}
        self.assertEqual(rules.validate_completion_rules(ok), ok)
        for bad in ({"min_attendance_pct": 0}, {"min_attendance_pct": 101}, {"min_attendance_pct": True},
                    {"min_attendance_pct": "80"}, {"require_assignments": "yes"}, {"nope": 1}):
            with self.assertRaises(ValidationError):
                rules.validate_completion_rules(bad)

    def test_attendance_threshold(self):
        e = ProgramEnrollment.objects.get(user=self.learner, cohort=self.ca)
        r = {"min_attendance_pct": 50}
        self.assertTrue(rules.attendance_ok(r, e))  # 1 of 1 present
        s2 = ProgramSession.objects.create(program=self.program, cohort=self.ca, order=2, title_en="S2", is_published=True)
        self.assertTrue(rules.attendance_ok(r, e))  # 1 of 2
        self.assertFalse(rules.attendance_ok({"min_attendance_pct": 51}, e))
        SessionAttendance.objects.create(session=s2, user=self.learner, status="excused")
        self.assertTrue(rules.attendance_ok({"min_attendance_pct": 100}, e))  # excused is taken out
        e2 = ProgramEnrollment.objects.get(user=self.l2, cohort=self.ca)
        self.assertFalse(rules.attendance_ok(r, e2))

    def test_no_sessions_means_not_met(self):
        e = ProgramEnrollment.objects.get(user=self.outsider, cohort=self.cb)
        ProgramSession.objects.filter(cohort=self.cb).delete()
        self.assertFalse(rules.attendance_ok({"min_attendance_pct": 10}, e))

    def test_unwired_keys_fail_closed_until_registered(self):
        e = ProgramEnrollment.objects.get(user=self.learner)
        self.assertFalse(rules.extra_checks_ok({"require_assignments": True}, e))
        rules.EXTERNAL_CHECKS["require_assignments"] = lambda enrollment: True
        try:
            self.assertTrue(rules.extra_checks_ok({"require_assignments": True}, e))
            self.assertFalse(rules.extra_checks_ok({"require_final_assessment": True}, e))
        finally:
            rules.EXTERNAL_CHECKS.pop("require_assignments")

    def _finish_all(self, user):
        for i, c in enumerate(self.courses):
            ProgramItem.objects.get_or_create(program=self.program, order=i, defaults={"item_type": "course", "course": c})
            CourseEnrollment.objects.update_or_create(user=user, course=c, defaults={"status": "completed"})

    def test_recompute_waits_for_attendance_then_completes(self):
        self._finish_all(self.l2)
        e = ProgramEnrollment.objects.get(user=self.l2, cohort=self.ca)
        recompute(e)
        e.refresh_from_db()
        self.assertEqual(e.status, "completed")  # default rules: today's behaviour
        self.program.completion_rules = {"min_attendance_pct": 100}
        self.program.save()
        recompute(e)
        e.refresh_from_db()
        self.assertEqual(e.status, "active")  # l2 never attended
        SessionAttendance.objects.create(session=self.s, user=self.l2, status="present")
        recompute(e)
        e.refresh_from_db()
        self.assertEqual(e.status, "completed")

    def test_recompute_blocks_on_unwired_assignment_key(self):
        self._finish_all(self.learner)
        self.program.completion_rules = {"require_assignments": True}
        self.program.save()
        e = ProgramEnrollment.objects.get(user=self.learner, cohort=self.ca)
        recompute(e)
        e.refresh_from_db()
        self.assertEqual(e.status, "active")
