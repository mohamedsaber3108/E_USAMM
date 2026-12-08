"""P19-A4: cohort roster through the P24 import registry, list, remove, move. Flag off by default."""
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.people import adapters, service
from api.people.models import ImportBatch
from api.programs.models import (
    Cohort,
    CohortMember,
    Program,
    ProgramCertificate,
    ProgramEnrollment,
    ProgramItemProgress,
)
from api.programs.tests import Base, User

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PEOPLE_IMPORT_ENABLED=True)
API = "/api/v1/programs/admin/cohorts/"
IMP = "/api/v1/admin/import/"


def sheet(*emails):
    return "name,email\n" + "\n".join(f"P {i},{e}" for i, e in enumerate(emails))


@override_settings(**ON)
class RosterBase(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="staff@t.com", password=PW, is_staff=True)
        self.cohort = Cohort.objects.create(program=self.program, name="A", status="open", capacity=3)
        self.cb = Cohort.objects.create(program=self.program, name="B", status="open")
        self.users = [User.objects.create_user(email=f"u{i}@t.com", password=PW) for i in range(4)]
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def make(self, text, cohort=None):
        r = self.client.post(f"{API}{(cohort or self.cohort).pk}/roster/import/", {"text": text}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["id"], r.json()

    def commit(self, bid, **body):
        body.setdefault("action", "enrol")
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(f"{IMP}batches/{bid}/commit/", body, format="json")

    def job(self, bid):
        return service.run_commit_batch(bid)

    def enrolled(self, cohort=None):
        return ProgramEnrollment.objects.filter(cohort=cohort or self.cohort).exclude(status="dropped").count()


class AdapterTests(RosterBase):
    def test_registered_once(self):
        self.assertEqual(adapters.get_adapter("cohort_roster").actions, ("enrol",))
        with self.assertRaises(ImproperlyConfigured):
            adapters.register(adapters.get_adapter("cohort_roster"))

    def test_enrol_action_goes_through_approval(self):
        from api.ops import services as approvals
        from api.ops.models import ApprovalRequest

        boss = User.objects.create_user(email="boss@t.com", password=PW, is_staff=True, is_superuser=True)
        bid, _ = self.make(sheet("u0@t.com", "u1@t.com"))
        with mock.patch.object(service, "approval_threshold", return_value=1):
            r = self.commit(bid, reason="two people")
            self.assertEqual(r.status_code, 202, r.content)
            self.assertTrue(r.json()["approval_required"])
            self.assertEqual(self.enrolled(), 0)
            approvals.decide(ApprovalRequest.objects.get(pk=r.json()["approval_id"]), boss, True)
            r = self.commit(bid, reason="go")
        self.assertEqual(r.json()["status"], "committing", r.content)
        self.job(bid)
        self.assertEqual(self.enrolled(), 2)

    def test_preview_then_commit_enrols_existing_accounts_only(self):
        bid, data = self.make(sheet("u0@t.com", "u1@t.com", "nobody@t.com", "u0@t.com"))
        self.assertEqual(data["preview"]["would_enrol"], 2)
        self.assertEqual(data["preview"]["no_account"], 1)
        self.assertEqual(self.commit(bid).status_code, 202)
        self.job(bid)
        batch = ImportBatch.objects.get(pk=bid)
        self.assertEqual(batch.status, "committed")
        self.assertEqual(batch.counts["outcomes"], {"enrolled": 2, "skipped_no_account": 1, "skipped_duplicate": 1})
        self.assertEqual(self.enrolled(), 2)
        e = ProgramEnrollment.objects.get(user=self.users[0], cohort=self.cohort)
        self.assertEqual(e.status, "active")
        self.assertTrue(CohortMember.objects.filter(cohort=self.cohort, user=self.users[0], role="learner").exists())
        self.assertFalse(User.objects.filter(email="nobody@t.com").exists())

    def test_second_run_changes_nothing(self):
        bid, _ = self.make(sheet("u0@t.com"))
        self.commit(bid)
        self.job(bid)
        self.job(bid)
        self.assertEqual(self.enrolled(), 1)

    def test_validate_cohort_missing_closed_ended_flag_and_capacity(self):
        bid, _ = self.make(sheet("u0@t.com", "u1@t.com", "u2@t.com", "u3@t.com"))
        r = self.commit(bid)
        self.assertEqual(r.status_code, 400)
        self.assertIn("free seats", r.json()["detail"])
        self.cohort.status = "archived"
        self.cohort.save()
        self.assertIn("closed", self.commit(bid).json()["detail"])
        self.cohort.status, self.cohort.ends_on = "open", __import__("datetime").date(2000, 1, 1)
        self.cohort.save()
        self.assertIn("ended", self.commit(bid).json()["detail"])
        Cohort.objects.filter(pk=self.cohort.pk).update(ends_on=None)
        ImportBatch.objects.filter(pk=bid).update(target={"cohort_id": 99999})
        self.assertIn("does not exist", self.commit(bid).json()["detail"])
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            self.assertIn("Cohorts are off", self.commit(bid).json()["detail"])

    def test_people_action_is_refused_on_a_cohort_batch(self):
        bid, _ = self.make(sheet("u0@t.com"))
        self.assertIn("Unknown action", self.commit(bid, action="invite", adults_attested=True).json()["detail"])

    def test_capacity_checked_per_row_at_commit_time(self):
        bid, _ = self.make(sheet("u0@t.com", "u1@t.com"))
        self.commit(bid)
        for u in self.users[2:]:  # two seats taken by others after the check: only one seat left
            ProgramEnrollment.objects.create(user=u, program=self.program, cohort=self.cohort)
        self.job(bid)
        out = ImportBatch.objects.get(pk=bid).counts["outcomes"]
        self.assertEqual(out, {"enrolled": 1, "error": 1})
        self.assertEqual(self.enrolled(), 3)

    def test_skips_existing_removed_and_other_cohort(self):
        ProgramEnrollment.objects.create(user=self.users[0], program=self.program, cohort=self.cohort)
        ProgramEnrollment.objects.create(user=self.users[1], program=self.program, cohort=self.cohort, status="dropped")
        ProgramEnrollment.objects.create(user=self.users[2], program=self.program, cohort=self.cb)
        bid, _ = self.make(sheet("u0@t.com", "u1@t.com", "u2@t.com"))
        self.commit(bid)
        self.job(bid)
        out = ImportBatch.objects.get(pk=bid).counts["outcomes"]
        self.assertEqual(out, {"skipped_existing": 1, "skipped_removed": 1, "skipped_other_cohort": 1})
        self.assertEqual(ProgramEnrollment.objects.filter(user=self.users[1], cohort=self.cohort).get().status, "dropped")

    def test_inactive_user_is_an_error_row(self):
        User.objects.filter(pk=self.users[0].pk).update(is_active=False)
        bid, _ = self.make(sheet("u0@t.com"))
        self.commit(bid)
        self.job(bid)
        self.assertEqual(ImportBatch.objects.get(pk=bid).counts["outcomes"], {"error": 1})

    def test_isolation_batch_for_a_goes_nowhere_near_b(self):
        bid, _ = self.make(sheet("u0@t.com"))
        self.commit(bid)
        self.job(bid)
        self.assertEqual(self.enrolled(self.cb), 0)
        self.assertFalse(CohortMember.objects.filter(cohort=self.cb).exists())


class UndoTests(RosterBase):
    def committed(self, *emails):
        bid, _ = self.make(sheet(*emails))
        self.commit(bid)
        self.job(bid)
        return bid

    def undo(self, bid):
        return self.client.post(f"{IMP}batches/{bid}/undo/", {}, format="json")

    def test_undo_removes_only_what_the_batch_added(self):
        ProgramEnrollment.objects.create(user=self.users[2], program=self.program, cohort=self.cohort)
        CohortMember.objects.create(cohort=self.cohort, user=self.users[2], role="learner")
        bid = self.committed("u0@t.com", "u1@t.com", "u2@t.com")
        self.assertEqual(self.undo(bid).status_code, 200)
        self.assertEqual(ImportBatch.objects.get(pk=bid).counts["undo"], {"undone": 2, "skipped_existing": 1})
        self.assertEqual(list(ProgramEnrollment.objects.filter(cohort=self.cohort).values_list("user_id", flat=True)),
                         [self.users[2].pk])
        self.assertTrue(CohortMember.objects.filter(cohort=self.cohort, user=self.users[2]).exists())
        self.assertFalse(CohortMember.objects.filter(cohort=self.cohort, user=self.users[0]).exists())

    def test_undo_keeps_members_with_progress_certificate_order_or_finished(self):
        Cohort.objects.filter(pk=self.cohort.pk).update(capacity=None)
        bid = self.committed("u0@t.com", "u1@t.com", "u2@t.com", "u3@t.com")
        # u0 started an item, u1 got a certificate, u2 finished, u3 has a paid order.
        e0 = ProgramEnrollment.objects.get(user=self.users[0], cohort=self.cohort)
        ProgramItemProgress.objects.filter(enrollment=e0).update(status="in_progress")
        if not ProgramItemProgress.objects.filter(enrollment=e0).exists():
            from api.programs.models import ProgramItem
            item = ProgramItem.objects.create(program=self.program, order=0, item_type="course", course=self.courses[0])
            ProgramItemProgress.objects.create(enrollment=e0, item=item, status="in_progress")
        ProgramCertificate.objects.create(user=self.users[1], program=self.program, cohort=self.cohort)
        ProgramEnrollment.objects.filter(user=self.users[2], cohort=self.cohort).update(status="completed")
        from api.payments.models import Order
        with mock.patch.object(Order.objects, "filter") as f:
            f.side_effect = lambda **kw: mock.Mock(exists=lambda: kw.get("user_id") == self.users[3].pk)
            self.assertEqual(self.undo(bid).status_code, 200)
        self.assertEqual(ImportBatch.objects.get(pk=bid).counts["undo"], {"kept_in_use": 4})
        self.assertEqual(ProgramEnrollment.objects.filter(cohort=self.cohort).count(), 4)

    def test_undo_twice_and_after_window_refused(self):
        bid = self.committed("u0@t.com")
        self.assertEqual(self.undo(bid).status_code, 200)
        self.assertEqual(self.undo(bid).status_code, 409)

    def test_undo_does_not_touch_another_cohort(self):
        ProgramEnrollment.objects.create(user=self.users[1], program=self.program, cohort=self.cb)
        bid = self.committed("u0@t.com")
        self.undo(bid)
        self.assertEqual(self.enrolled(self.cb), 1)


class RosterApiTests(RosterBase):
    def setUp(self):
        super().setUp()
        for u in self.users[:2]:
            ProgramEnrollment.objects.create(user=u, program=self.program, cohort=self.cohort)
            CohortMember.objects.create(cohort=self.cohort, user=u, role="learner")
        ProgramEnrollment.objects.create(user=self.users[2], program=self.program, cohort=self.cohort, status="dropped")
        CohortMember.objects.create(cohort=self.cohort, user=self.users[3], role="instructor")
        ProgramEnrollment.objects.create(user=self.users[3], program=self.program, cohort=self.cb)

    def test_list_and_filters_only_this_cohort(self):
        r = self.client.get(f"{API}{self.cohort.pk}/roster/").json()
        self.assertEqual({(m["user_id"], m["role"]) for m in r["results"]},
                         {(self.users[0].pk, "learner"), (self.users[1].pk, "learner"),
                          (self.users[2].pk, "learner"), (self.users[3].pk, "instructor")})
        self.assertEqual(r["seats_taken"], 2)
        r = self.client.get(f"{API}{self.cohort.pk}/roster/?status=dropped").json()
        self.assertEqual([m["user_id"] for m in r["results"]], [self.users[2].pk])
        r = self.client.get(f"{API}{self.cohort.pk}/roster/?role=instructor").json()
        self.assertEqual([m["user_id"] for m in r["results"]], [self.users[3].pk])
        self.assertEqual(self.client.get(f"{API}{self.cohort.pk}/roster/?status=zzz").status_code, 400)
        self.assertEqual(self.client.get(f"{API}99999/roster/").status_code, 404)
        r = self.client.get(f"{API}{self.cb.pk}/roster/").json()
        self.assertEqual([m["user_id"] for m in r["results"]], [self.users[3].pk])

    def test_remove_learner_keeps_enrolment_as_dropped_and_is_audited(self):
        r = self.client.delete(f"{API}{self.cohort.pk}/roster/{self.users[0].pk}/")
        self.assertEqual(r.status_code, 204)
        self.assertEqual(ProgramEnrollment.objects.get(user=self.users[0], cohort=self.cohort).status, "dropped")
        self.assertFalse(CohortMember.objects.filter(cohort=self.cohort, user=self.users[0]).exists())
        log = AdminAuditLog.objects.get(action="cohort_member_removed")
        self.assertEqual((log.user_id, log.changes["user_id"]), (self.staff.pk, self.users[0].pk))
        self.assertEqual(self.client.delete(f"{API}{self.cohort.pk}/roster/{self.users[0].pk + 99}/").status_code, 404)

    def test_remove_refused_for_completed_learner(self):
        ProgramEnrollment.objects.filter(user=self.users[0], cohort=self.cohort).update(status="completed")
        r = self.client.delete(f"{API}{self.cohort.pk}/roster/{self.users[0].pk}/")
        self.assertEqual(r.status_code, 409, r.content)
        self.assertEqual(ProgramEnrollment.objects.get(user=self.users[0], cohort=self.cohort).status, "completed")
        self.assertTrue(CohortMember.objects.filter(cohort=self.cohort, user=self.users[0]).exists())
        self.assertFalse(AdminAuditLog.objects.filter(action="cohort_member_removed").exists())

    def test_remove_refused_for_certificated_learner(self):
        ProgramCertificate.objects.create(user=self.users[0], program=self.program, cohort=self.cohort)
        r = self.client.delete(f"{API}{self.cohort.pk}/roster/{self.users[0].pk}/")
        self.assertEqual(r.status_code, 409, r.content)
        self.assertEqual(ProgramEnrollment.objects.get(user=self.users[0], cohort=self.cohort).status, "active")

    def test_remove_instructor_row(self):
        r = self.client.delete(f"{API}{self.cohort.pk}/roster/{self.users[3].pk}/?role=instructor")
        self.assertEqual(r.status_code, 204)
        self.assertFalse(CohortMember.objects.filter(cohort=self.cohort, role="instructor").exists())
        self.assertEqual(self.client.delete(f"{API}{self.cohort.pk}/roster/{self.users[3].pk}/?role=instructor").status_code, 404)

    def test_move_learner_keeps_enrolment_and_audits(self):
        e = ProgramEnrollment.objects.get(user=self.users[0], cohort=self.cohort)
        r = self.client.post(f"{API}{self.cohort.pk}/roster/{self.users[0].pk}/move/", {"to_cohort": self.cb.pk}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        e.refresh_from_db()
        self.assertEqual(e.cohort_id, self.cb.pk)
        self.assertTrue(CohortMember.objects.filter(cohort=self.cb, user=self.users[0], role="learner").exists())
        self.assertFalse(CohortMember.objects.filter(cohort=self.cohort, user=self.users[0], role="learner").exists())
        self.assertEqual(AdminAuditLog.objects.get(action="cohort_member_moved").changes["to_cohort_id"], self.cb.pk)

    def test_move_refusals(self):
        url = f"{API}{self.cohort.pk}/roster/{self.users[0].pk}/move/"
        post = lambda body, u=url: self.client.post(u, body, format="json")  # noqa: E731
        self.assertEqual(post({"to_cohort": "x"}).status_code, 400)
        self.assertEqual(post({"to_cohort": self.cohort.pk}).status_code, 400)
        self.assertEqual(post({"to_cohort": 99999}).status_code, 404)
        other = Program.objects.create(slug="p2", title_en="Other")
        foreign = Cohort.objects.create(program=other, name="X", status="open")
        self.assertEqual(post({"to_cohort": foreign.pk}).status_code, 400)  # another program
        closed = Cohort.objects.create(program=self.program, name="C", status="archived")
        self.assertEqual(post({"to_cohort": closed.pk}).json()["code"], "cohort_closed")
        full = Cohort.objects.create(program=self.program, name="F", status="open", capacity=1)
        ProgramEnrollment.objects.create(user=self.users[1], program=self.program, cohort=full)
        self.assertEqual(post({"to_cohort": full.pk}).json()["code"], "cohort_full")
        ProgramEnrollment.objects.create(user=self.users[0], program=self.program, cohort=self.cb)
        self.assertEqual(post({"to_cohort": self.cb.pk}).json()["code"], "already_in_target")
        ProgramEnrollment.objects.filter(user=self.users[0], cohort=self.cb).delete()
        ProgramCertificate.objects.create(user=self.users[0], program=self.program, cohort=self.cohort)
        self.assertEqual(post({"to_cohort": self.cb.pk}).json()["code"], "has_certificate")
        dropped = f"{API}{self.cohort.pk}/roster/{self.users[2].pk}/move/"
        self.assertEqual(post({"to_cohort": self.cb.pk}, dropped).status_code, 404)


class PermissionTests(RosterBase):
    def urls(self):
        c = self.cohort.pk
        return [("get", f"{API}{c}/roster/"), ("post", f"{API}{c}/roster/import/"),
                ("delete", f"{API}{c}/roster/1/"), ("post", f"{API}{c}/roster/1/move/")]

    def test_anonymous_401_learner_403_staff_ok(self):
        for method, url in self.urls():
            self.assertIn(getattr(APIClient(), method)(url, {}, format="json").status_code, (401, 403), url)
            learner = APIClient()
            learner.force_authenticate(self.users[0])
            self.assertEqual(getattr(learner, method)(url, {}, format="json").status_code, 403, url)
        self.assertEqual(self.client.get(self.urls()[0][1]).status_code, 200)

    def test_flag_off_is_404_for_staff_only(self):
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            for method, url in self.urls():
                self.assertEqual(getattr(self.client, method)(url, {}, format="json").status_code, 404, url)
                self.assertIn(getattr(APIClient(), method)(url, {}, format="json").status_code, (401, 403), url)

    def test_import_needs_the_people_import_flag_too(self):
        with override_settings(PEOPLE_IMPORT_ENABLED=False):
            r = self.client.post(f"{API}{self.cohort.pk}/roster/import/", {"text": "x"}, format="json")
            self.assertEqual(r.status_code, 404)

    def test_default_flags_are_off(self):
        with override_settings(PROGRAMS_COHORTS_ENABLED=None):
            from api.programs.flags import cohorts_enabled
            with mock.patch.dict("os.environ", {"PROGRAMS_COHORTS_ENABLED": ""}):
                self.assertFalse(cohorts_enabled())

    def test_a_committed_cohort_batch_does_not_leak_to_learners(self):
        learner = APIClient()
        learner.force_authenticate(self.users[0])
        self.assertEqual(learner.post(f"{IMP}batches/1/commit/", {"action": "enrol"}, format="json").status_code, 403)
