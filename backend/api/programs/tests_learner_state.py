"""P19-A6-T1..T3: learner state machine, join clicks, at-risk tasks."""
from datetime import timedelta
from unittest import mock

from django.db import IntegrityError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from api.core.models import AdminAuditLog
from api.programs import learner_state as ls
from api.programs.models import (
    AtRiskTask,
    CohortMember,
    LearnerCohortState,
    LearnerStateChange,
    ProgramCertificate,
    ProgramEnrollment,
    ProgramSession,
    SessionAttendance,
    SessionJoinClick,
)
from api.programs.tests import User
from api.programs.tests_sessions_live import LiveBase, PW

ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_LEARNER_STATE_ENABLED=True)


class StateBase(LiveBase):
    def setUp(self):
        super().setUp()
        self.enr = ProgramEnrollment.objects.get(user=self.learner, cohort=self.ca)

    def age(self, days=30):
        ProgramEnrollment.objects.filter(pk=self.enr.pk).update(enrolled_at=timezone.now() - timedelta(days=days))
        self.enr.refresh_from_db()

    def states_url(self, cohort=None):
        return reverse("programs:cohort-learner-states", args=[(cohort or self.ca).pk])

    def tasks_url(self, cohort=None):
        return reverse("programs:cohort-at-risk-tasks", args=[(cohort or self.ca).pk])

    def sync(self):
        return ls.sync_cohort(self.ca)

    def state(self):
        return LearnerCohortState.objects.get(cohort=self.ca, user=self.learner).state


@override_settings(**ON)
class StateMachineTests(StateBase):
    def test_new_learner_is_enrolled_then_active_after_check_in(self):
        self.sync()
        self.assertEqual(self.state(), "enrolled")
        SessionAttendance.objects.create(session=self.s, user=self.learner, status="present")
        self.sync()
        self.assertEqual(self.state(), "active")

    def test_inactive_learner_in_running_cohort_is_at_risk_with_one_task(self):
        self.age()
        self.sync()
        self.sync()
        self.assertEqual(self.state(), "at_risk")
        self.assertEqual(AtRiskTask.objects.filter(user=self.learner, status="open").count(), 1)

    def test_no_at_risk_when_cohort_not_running(self):
        self.ca.status = "open"
        self.ca.save()
        self.age()
        self.sync()
        self.assertEqual(self.state(), "enrolled")

    def test_recovery_closes_the_task(self):
        self.age()
        self.sync()
        SessionAttendance.objects.create(session=self.s, user=self.learner, status="present")
        self.sync()
        self.assertEqual(self.state(), "active")
        self.assertEqual(AtRiskTask.objects.get(user=self.learner).status, "auto_closed")

    def test_missed_two_sessions_in_a_row(self):
        past = timezone.now() - timedelta(days=3)
        ProgramSession.objects.filter(pk=self.s.pk).update(starts_at=past)
        ProgramSession.objects.create(program=self.program, cohort=self.ca, order=2, title_en="S2",
                                      is_published=True, starts_at=past + timedelta(days=1), duration_minutes=60)
        self.sync()
        self.assertEqual(self.state(), "at_risk")
        self.assertEqual(LearnerCohortState.objects.get(user=self.learner).reasons, ["missed_sessions"])
        SessionAttendance.objects.create(session=self.s, user=self.learner, status="excused")
        self.sync()
        self.assertNotEqual(self.state(), "at_risk")

    def test_completed_never_goes_down(self):
        self.enr.status = "completed"
        self.enr.save()
        self.sync()
        self.assertEqual(self.state(), "completed")
        ProgramEnrollment.objects.filter(pk=self.enr.pk).update(status="active")
        self.age()
        self.sync()
        self.assertEqual(self.state(), "completed")
        for lower in ("withdrawn", "at_risk", "active", "enrolled"):
            self.assertEqual(ls.apply(self.ca, self.learner.pk, lower, []), "completed")

    def test_certified_is_top_and_completed_can_reach_it(self):
        self.enr.status = "completed"
        self.enr.save()
        self.sync()
        ProgramCertificate.objects.create(user=self.learner, program=self.program, cohort=self.ca, enrollment=self.enr)
        self.sync()
        self.assertEqual(self.state(), "certified")
        self.assertEqual(ls.apply(self.ca, self.learner.pk, "completed", []), "certified")

    def test_withdrawn_when_dropped_and_task_closed(self):
        self.age()
        self.sync()
        ProgramEnrollment.objects.filter(pk=self.enr.pk).update(status="dropped")
        self.sync()
        self.assertEqual(self.state(), "withdrawn")
        self.assertFalse(AtRiskTask.objects.filter(status="open").exists())

    def test_certified_never_moves_down(self):
        ProgramCertificate.objects.create(user=self.learner, program=self.program, cohort=self.ca, enrollment=self.enr)
        self.sync()
        self.assertEqual(self.state(), "certified")
        ProgramEnrollment.objects.filter(pk=self.enr.pk).update(status="dropped")
        self.age()
        self.sync()
        self.assertEqual(self.state(), "certified")
        for lower in ("completed", "withdrawn", "at_risk", "active", "enrolled"):
            self.assertEqual(ls.apply(self.ca, self.learner.pk, lower, ["inactive"]), "certified")
        self.assertFalse(AtRiskTask.objects.filter(user=self.learner, status="open").exists())

    def test_at_risk_tasks_are_unique_per_member_and_reason(self):
        past = timezone.now() - timedelta(days=20)
        ProgramSession.objects.filter(pk=self.s.pk).update(starts_at=past)
        ProgramSession.objects.create(program=self.program, cohort=self.ca, order=2, title_en="S2",
                                      is_published=True, starts_at=past + timedelta(days=1), duration_minutes=60)
        self.age()
        for _ in range(3):
            self.sync()
        reasons = sorted(AtRiskTask.objects.filter(user=self.learner, status="open").values_list("reason", flat=True))
        self.assertEqual(reasons, ["inactive", "missed_sessions"])

    def test_first_row_race_retries_once(self):
        real = ls._apply
        calls = []

        def racing(cohort, user_id, state, reasons, *a, **kw):
            calls.append(1)
            if len(calls) == 1:  # another writer created the row first
                LearnerCohortState.objects.create(cohort=cohort, user_id=user_id, state="enrolled", reasons=[])
                raise IntegrityError("duplicate")
            return real(cohort, user_id, state, reasons, *a, **kw)

        with mock.patch.object(ls, "_apply", racing):
            self.assertEqual(ls.apply(self.ca, self.learner.pk, "active", []), "active")
        self.assertEqual(len(calls), 2)
        self.assertEqual(LearnerCohortState.objects.filter(cohort=self.ca, user=self.learner).count(), 1)

    def test_changes_are_recorded_and_audited(self):
        self.age()
        self.sync()
        self.sync()
        changes = list(LearnerStateChange.objects.filter(user=self.learner).values_list("from_state", "to_state"))
        self.assertEqual(changes, [("", "at_risk")])
        self.assertEqual(AdminAuditLog.objects.filter(action="learner_state_changed").count(), 1)

    def test_dismissed_task_is_not_recreated_at_once(self):
        self.age()
        self.sync()
        t = AtRiskTask.objects.get(user=self.learner)
        t.status, t.resolved_at = "dismissed", timezone.now()
        t.save()
        self.sync()
        self.assertEqual(AtRiskTask.objects.filter(user=self.learner).count(), 1)


@override_settings(**ON)
class StateApiTests(StateBase):
    def test_permission_order(self):
        for url in (self.states_url(), self.tasks_url()):
            self.assertEqual(self.api().get(url).status_code, 401)
            self.assertEqual(self.api(self.learner).get(url).status_code, 403)
            self.assertEqual(self.api(self.outsider).get(url).status_code, 403)
            self.assertEqual(self.api(self.instr).get(url).status_code, 200)
            self.assertEqual(self.api(self.staff).get(url).status_code, 200)

    def test_instructor_of_another_cohort_sees_nothing(self):
        other = User.objects.create_user(email="instr-b@t.com", password=PW)
        CohortMember.objects.create(cohort=self.cb, user=other, role="instructor")
        self.assertEqual(self.api(other).get(self.tasks_url()).status_code, 403)
        self.assertEqual(self.api(other).get(self.states_url()).status_code, 403)

    def test_flag_off_is_404_only_for_staff(self):
        with override_settings(PROGRAMS_LEARNER_STATE_ENABLED=False):
            self.assertEqual(self.api().get(self.states_url()).status_code, 401)
            self.assertEqual(self.api(self.learner).get(self.states_url()).status_code, 403)
            self.assertEqual(self.api(self.staff).get(self.states_url()).status_code, 404)
            self.assertEqual(self.api(self.instr).get(self.tasks_url()).status_code, 404)

    def test_refresh_then_list_with_labels(self):
        self.age()
        r = self.api(self.instr).post(self.states_url())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["counts"]["at_risk"], 1)
        r = self.api(self.instr).get(self.states_url())
        row = r.data["results"][0]
        self.assertEqual((row["state"], row["label_ar"]), ("at_risk", "معرّض للتعثر"))
        self.assertEqual(r.data["count"], 1)  # only cohort A's learner
        tasks = self.api(self.instr).get(self.tasks_url()).data["results"]
        self.assertEqual(tasks[0]["reason"], "inactive")
        self.assertTrue(tasks[0]["reason_ar"])

    def test_counts_are_per_state_not_per_user(self):
        for u in (self.learner, self.outsider):
            LearnerCohortState.objects.create(cohort=self.ca, user=u, state="at_risk", reasons=[])
        r = self.api(self.instr).get(self.states_url())
        self.assertEqual(r.data["counts"]["at_risk"], 2)
        self.assertEqual(r.data["count"], 2)

    def test_resolve_task_with_audit(self):
        self.age()
        self.sync()
        t = AtRiskTask.objects.get(user=self.learner)
        url = reverse("programs:cohort-at-risk-task", args=[self.ca.pk, t.pk])
        self.assertEqual(self.api(self.instr).patch(url, {"status": "bogus"}, format="json").status_code, 400)
        r = self.api(self.instr).patch(url, {"status": "done", "note": "called"}, format="json")
        self.assertEqual((r.status_code, r.data["status"]), (200, "done"))
        self.assertEqual(self.api(self.instr).patch(url, {"status": "done"}, format="json").status_code, 409)
        self.assertTrue(AdminAuditLog.objects.filter(model_name="AtRiskTask").exists())

    def test_task_of_other_cohort_is_404(self):
        self.age()
        self.sync()
        t = AtRiskTask.objects.get(user=self.learner)
        url = reverse("programs:cohort-at-risk-task", args=[self.cb.pk, t.pk])
        self.assertEqual(self.api(self.staff).patch(url, {"status": "done"}, format="json").status_code, 404)


@override_settings(**ON)
class JoinClickTests(StateBase):
    def setUp(self):
        super().setUp()
        ProgramSession.objects.filter(pk=self.s.pk).update(join_url="https://meet.example.com/room", mode="online")
        self.url = reverse("programs:session-join", args=[self.s.pk])

    def test_redirects_and_stores_one_click(self):
        r = self.api(self.learner).get(self.url)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "https://meet.example.com/room")
        self.assertEqual(SessionJoinClick.objects.filter(user=self.learner, session=self.s).count(), 1)

    def test_tracking_failure_still_redirects(self):
        with mock.patch.object(SessionJoinClick.objects, "create", side_effect=RuntimeError("db down")):
            r = self.api(self.learner).get(self.url)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "https://meet.example.com/room")

    def test_unsafe_scheme_is_404_and_not_tracked(self):
        ProgramSession.objects.filter(pk=self.s.pk).update(join_url="javascript:alert(1)")
        self.assertEqual(self.api(self.learner).get(self.url).status_code, 404)
        self.assertEqual(SessionJoinClick.objects.count(), 0)

    def test_click_row_has_no_ip_or_agent_field(self):
        names = {f.name for f in SessionJoinClick._meta.get_fields()}
        self.assertEqual(names, {"id", "session", "user", "clicked_at"})

    def test_click_counts_as_activity(self):
        self.api(self.learner).get(self.url)
        self.sync()
        self.assertEqual(self.state(), "active")

    def test_other_cohort_anonymous_and_flag_off(self):
        self.assertEqual(self.api(self.outsider).get(self.url).status_code, 404)
        self.assertEqual(self.api().get(self.url).status_code, 401)
        with override_settings(PROGRAMS_LEARNER_STATE_ENABLED=False):
            self.assertEqual(self.api(self.learner).get(self.url).status_code, 404)
        self.assertEqual(SessionJoinClick.objects.count(), 0)

    def test_in_person_and_cancelled(self):
        ProgramSession.objects.filter(pk=self.s.pk).update(is_cancelled=True)
        self.assertEqual(self.api(self.learner).get(self.url).status_code, 409)
        ProgramSession.objects.filter(pk=self.s.pk).update(is_cancelled=False, mode="in_person")
        self.assertEqual(self.api(self.learner).get(self.url).status_code, 404)
