"""P19-A4-T1/T5: cohort signup modes, capacity, waitlist, 18+ gate, staff decisions, isolation."""
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.programs.models import Cohort, CohortMember, CohortSignup, ProgramEnrollment
from api.programs.tests_cohorts import BASE, ON, CohortBase

User = get_user_model()
S = CohortSignup


class SignupBase(CohortBase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="st@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        for u in (self.user, self.other, self.third):
            u.profile.age_confirmed_at = timezone.now()
            u.profile.save(update_fields=["age_confirmed_at"])

    def url(self, cohort=None, slug="p1"):
        return f"{BASE}{slug}/cohorts/{(cohort or self.ca).pk}/signup/"

    def signup(self, user, cohort=None, **body):
        c = APIClient()
        c.force_authenticate(user)
        return c.post(self.url(cohort), body, format="json")

    def as_staff(self, path, method="post"):
        c = APIClient()
        c.force_authenticate(self.staff)
        return getattr(c, method)(f"{BASE}admin/{path}", {}, format="json")


@override_settings(**ON)
class ModeTests(SignupBase):
    def test_open_enrols_with_seat(self):
        r = self.signup(self.user)
        self.assertEqual((r.status_code, r.json()["status"]), (201, "enrolled"))
        self.assertTrue(ProgramEnrollment.objects.filter(user=self.user, cohort=self.ca).exists())
        self.assertTrue(CohortMember.objects.filter(user=self.user, cohort=self.ca).exists())

    def test_signup_is_idempotent(self):
        self.signup(self.user)
        self.signup(self.user)
        self.assertEqual(ProgramEnrollment.objects.filter(user=self.user, cohort=self.ca).count(), 1)

    def test_closed_refuses(self):
        self.ca.signup_mode = "closed"
        self.ca.save()
        r = self.signup(self.user)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "signup_closed"))

    def test_invite_only_refuses_without_invite_and_admits_with_one(self):
        self.ca.signup_mode = "invite_only"
        self.ca.save()
        self.assertEqual(self.signup(self.user).json()["code"], "invite_only")
        S.objects.create(cohort=self.ca, user=self.user, status="invited")
        self.assertEqual(self.signup(self.user).json()["status"], "enrolled")

    def test_approval_mode_waits_without_a_seat(self):
        self.ca.signup_mode = "approval"
        self.ca.save()
        r = self.signup(self.user)
        self.assertEqual((r.status_code, r.json()["status"]), (202, "pending"))
        self.assertFalse(ProgramEnrollment.objects.filter(user=self.user).exists())

    def test_draft_cohort_and_wrong_program_are_unavailable(self):
        self.ca.status = "draft"
        self.ca.save()
        self.assertEqual(self.signup(self.user).json()["code"], "cohort_unavailable")
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertEqual(c.post(f"{BASE}nope/cohorts/{self.cb.pk}/signup/", {}, format="json").status_code, 404)

    def test_paid_program_records_intent_only(self):
        self.program.access_mode = "paid"
        self.program.save()
        r = self.signup(self.user)
        self.assertEqual(r.json()["status"], "payment_intent")
        self.assertTrue(r.json()["payment_required"])
        self.assertFalse(ProgramEnrollment.objects.filter(user=self.user).exists())


@override_settings(**ON)
class AgeGateTests(SignupBase):
    def test_unconfirmed_user_is_refused_then_admitted_with_confirmation(self):
        self.user.profile.age_confirmed_at = None
        self.user.profile.save(update_fields=["age_confirmed_at"])
        r = self.signup(self.user)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "age_confirmation_required"))
        self.assertEqual(self.signup(self.user, confirm_18="yes").status_code, 403)
        self.assertEqual(self.signup(self.user, confirm_18=True).json()["status"], "enrolled")
        self.user.profile.refresh_from_db()
        self.assertIsNotNone(self.user.profile.age_confirmed_at)


@override_settings(**ON)
class WaitlistTests(SignupBase):
    def fill(self):
        self.signup(self.user)
        self.signup(self.other)

    def test_full_cohort_waitlists_in_order(self):
        self.fill()
        r = self.signup(self.third)
        self.assertEqual((r.status_code, r.json()["status"], r.json()["waitlist_position"]), (202, "waitlisted", 1))
        self.assertFalse(ProgramEnrollment.objects.filter(user=self.third).exists())

    def test_withdraw_promotes_oldest_waitlisted(self):
        self.fill()
        self.signup(self.third)
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertEqual(c.delete(self.url()).json()["status"], "withdrawn")
        self.assertEqual(S.objects.get(user=self.third, cohort=self.ca).status, "enrolled")
        self.assertTrue(ProgramEnrollment.objects.filter(user=self.third, cohort=self.ca, status="active").exists())

    def test_drop_saved_by_staff_promotes(self):
        self.fill()
        self.signup(self.third)
        e = ProgramEnrollment.objects.get(user=self.other, cohort=self.ca)
        e.status = "dropped"
        e.save()
        self.assertEqual(S.objects.get(user=self.other, cohort=self.ca).status, "withdrawn")
        self.assertEqual(S.objects.get(user=self.third, cohort=self.ca).status, "enrolled")

    def test_promote_endpoint_after_capacity_raise(self):
        self.fill()
        self.signup(self.third)
        self.ca.capacity = 3
        self.ca.save()
        r = self.as_staff(f"cohorts/{self.ca.pk}/promote/")
        self.assertEqual(r.json(), {"promoted": 1})
        self.assertTrue(AdminAuditLog.objects.filter(action="promote_waitlist").exists())

    def test_dropped_user_can_rejoin_queue(self):
        self.fill()
        c = APIClient()
        c.force_authenticate(self.user)
        c.delete(self.url())
        self.assertEqual(self.signup(self.user).json()["status"], "enrolled")  # seat free again

    def test_legacy_enroll_cannot_jump_the_queue_or_a_non_open_cohort(self):
        self.fill()
        self.signup(self.third)
        self.ca.capacity = 3
        self.ca.save()
        c = APIClient()
        c.force_authenticate(self.third)
        late = User.objects.create_user(email="late@t.com", password="Str0ng-Test-Pass!42")
        c.force_authenticate(late)
        r = c.post(f"{BASE}p1/enroll/", {"cohort": self.ca.pk, "confirm_18": True}, format="json")
        self.assertEqual(r.status_code, 409)
        self.ca.signup_mode = "approval"
        self.ca.save()
        r = c.post(f"{BASE}p1/enroll/", {"cohort": self.ca.pk}, format="json")
        self.assertEqual(r.status_code, 400)


@override_settings(**ON)
class StaffDecisionTests(SignupBase):
    def setUp(self):
        super().setUp()
        self.ca.signup_mode = "approval"
        self.ca.save()

    def test_approve_enrols_and_is_audited(self):
        self.signup(self.user)
        row = S.objects.get(user=self.user)
        r = self.as_staff(f"signups/{row.pk}/approve/")
        self.assertEqual(r.json()["status"], "enrolled")
        self.assertEqual(r.json()["decided_by"], self.staff.pk)
        self.assertTrue(ProgramEnrollment.objects.filter(user=self.user, cohort=self.ca).exists())
        log = AdminAuditLog.objects.get(action="approve", model_name="CohortSignup")
        self.assertEqual(log.changes["to"], "enrolled")

    def test_approve_when_full_goes_to_waitlist(self):
        for u in (self.user, self.other, self.third):
            self.signup(u)
        ids = list(S.objects.order_by("id").values_list("pk", flat=True))
        for pk in ids:
            self.as_staff(f"signups/{pk}/approve/")
        self.assertEqual(S.objects.filter(status="enrolled").count(), 2)
        self.assertEqual(S.objects.filter(status="waitlisted").count(), 1)

    def test_reject_blocks_resignup_and_is_audited(self):
        self.signup(self.user)
        row = S.objects.get(user=self.user)
        self.assertEqual(self.as_staff(f"signups/{row.pk}/reject/").json()["status"], "rejected")
        self.assertEqual(self.signup(self.user).json()["code"], "signup_rejected")
        self.assertTrue(AdminAuditLog.objects.filter(action="reject", model_name="CohortSignup").exists())

    def test_no_self_approval(self):
        self.staff.profile.age_confirmed_at = timezone.now()
        self.staff.profile.save(update_fields=["age_confirmed_at"])
        self.signup(self.staff)
        row = S.objects.get(user=self.staff)
        r = self.as_staff(f"signups/{row.pk}/approve/")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "self_decision"))
        self.assertEqual(S.objects.get(pk=row.pk).status, "pending")
        self.assertFalse(AdminAuditLog.objects.filter(model_name="CohortSignup").exists())

    def test_cannot_decide_twice_or_unknown(self):
        self.signup(self.user)
        row = S.objects.get(user=self.user)
        self.as_staff(f"signups/{row.pk}/approve/")
        self.assertEqual(self.as_staff(f"signups/{row.pk}/reject/").status_code, 409)
        self.assertEqual(self.as_staff("signups/99999/approve/").status_code, 404)

    def test_list_filters_by_status(self):
        self.signup(self.user)
        r = self.as_staff(f"cohorts/{self.ca.pk}/signups/?status=pending", "get")
        self.assertEqual(r.json()["count"], 1)
        self.assertEqual(self.as_staff(f"cohorts/{self.ca.pk}/signups/?status=enrolled", "get").json()["count"], 0)


@override_settings(**ON)
class IsolationTests(SignupBase):
    def test_anonymous_is_refused(self):
        c = APIClient()
        self.assertEqual(c.post(self.url(), {}, format="json").status_code, 401)
        self.assertEqual(c.get(self.url()).status_code, 401)
        self.assertEqual(c.post(f"{BASE}admin/signups/1/approve/", {}, format="json").status_code, 401)

    def test_learner_cannot_use_staff_routes(self):
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertEqual(c.post(f"{BASE}admin/signups/1/approve/", {}, format="json").status_code, 403)
        self.assertEqual(c.get(f"{BASE}admin/cohorts/{self.ca.pk}/signups/").status_code, 403)
        self.assertEqual(c.post(f"{BASE}admin/cohorts/{self.ca.pk}/promote/", {}, format="json").status_code, 403)

    def test_learner_sees_only_own_signup_and_cohort_must_match_program(self):
        self.signup(self.user)
        c = APIClient()
        c.force_authenticate(self.other)
        self.assertIsNone(c.get(self.url()).json()["status"])
        self.assertEqual(c.delete(self.url()).status_code, 404)
        self.assertEqual(ProgramEnrollment.objects.filter(user=self.user, cohort=self.ca).count(), 1)

    def test_signup_in_one_cohort_gives_no_access_to_another(self):
        self.signup(self.user, self.ca)
        self.session(1, self.cb, "https://b.example.com/j")
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertNotIn("b.example.com", str(c.get(f"{BASE}p1/sessions/").json()))

    def test_flag_off_answers_404_after_auth(self):
        with override_settings(PROGRAMS_COHORTS_ENABLED=False):
            c = APIClient()
            self.assertEqual(c.post(self.url(), {}, format="json").status_code, 401)
            c.force_authenticate(self.user)
            self.assertEqual(c.post(self.url(), {}, format="json").status_code, 404)
            c.force_authenticate(self.staff)
            self.assertEqual(c.get(f"{BASE}admin/cohorts/{self.ca.pk}/signups/").status_code, 404)

    def test_default_mode_is_open_so_existing_cohorts_do_not_change(self):
        self.assertEqual(Cohort.objects.create(program=self.program, name="Z").signup_mode, "open")


@override_settings(**ON)
class ReviewRound2Tests(SignupBase):
    def legacy_enroll(self, user, **body):
        c = APIClient()
        c.force_authenticate(user)
        return c.post(f"{BASE}p1/enroll/", {"cohort": self.ca.pk, **body}, format="json")

    def test_legacy_enroll_needs_18_plus(self):
        self.user.profile.age_confirmed_at = None
        self.user.profile.save(update_fields=["age_confirmed_at"])
        r = self.legacy_enroll(self.user)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "age_confirmation_required"))
        self.assertFalse(ProgramEnrollment.objects.filter(user=self.user).exists())
        self.assertEqual(self.legacy_enroll(self.user, confirm_18=True).status_code, 201)

    def test_paid_approval_mode_waits_for_staff_then_intent(self):
        self.program.access_mode = "paid"
        self.program.save()
        self.ca.signup_mode = "approval"
        self.ca.save()
        self.assertEqual(self.signup(self.user).json()["status"], "pending")
        row = S.objects.get(user=self.user)
        self.assertEqual(self.as_staff(f"signups/{row.pk}/approve/").json()["status"], "payment_intent")
        self.assertFalse(ProgramEnrollment.objects.filter(user=self.user).exists())

    def test_withdraw_ends_membership_and_access(self):
        self.signup(self.user)
        self.session(1, self.ca, "https://a.example.com/j")
        c = APIClient()
        c.force_authenticate(self.user)
        self.assertIn("a.example.com", str(c.get(f"{BASE}p1/sessions/").json()))
        c.delete(self.url())
        self.assertFalse(CohortMember.objects.filter(user=self.user, cohort=self.ca).exists())
        self.assertNotIn("a.example.com", str(c.get(f"{BASE}p1/sessions/").json()))

    def _withdraw_refused(self, code):
        c = APIClient()
        c.force_authenticate(self.user)
        r = c.delete(self.url())
        self.assertEqual((r.status_code, r.json()["code"]), (409, code))
        e = ProgramEnrollment.objects.get(user=self.user, cohort=self.ca)
        return e

    def test_withdraw_refused_for_completed_learner(self):
        self.signup(self.user)
        ProgramEnrollment.objects.filter(user=self.user, cohort=self.ca).update(status="completed")
        e = self._withdraw_refused("already_completed")
        self.assertEqual(e.status, "completed")
        self.assertTrue(CohortMember.objects.filter(user=self.user, cohort=self.ca, role="learner").exists())
        self.assertEqual(S.objects.get(user=self.user, cohort=self.ca).status, "enrolled")

    def _certified(self, cohort):
        from api.programs.models import ProgramCertificate

        e = ProgramEnrollment.objects.get(user=self.user, cohort=self.ca)
        ProgramCertificate.objects.create(user=self.user, program=self.program, enrollment=e, cohort=cohort)

    def test_withdraw_refused_for_certificated_learner(self):
        self.signup(self.user)
        self._certified(self.ca)
        e = self._withdraw_refused("has_certificate")
        self.assertEqual(e.status, "active")
        self.assertTrue(CohortMember.objects.filter(user=self.user, cohort=self.ca, role="learner").exists())

    def test_withdraw_refused_for_certificate_with_null_cohort(self):
        self.signup(self.user)
        self._certified(None)
        e = self._withdraw_refused("has_certificate")
        self.assertEqual(e.status, "active")
        self.assertTrue(CohortMember.objects.filter(user=self.user, cohort=self.ca, role="learner").exists())

    def test_program_enroll_without_cohort_needs_18_plus(self):
        self.user.profile.age_confirmed_at = None
        self.user.profile.save(update_fields=["age_confirmed_at"])
        c = APIClient()
        c.force_authenticate(self.user)
        r = c.post(f"{BASE}p1/enroll/", {}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "age_confirmation_required"))
        self.assertFalse(ProgramEnrollment.objects.filter(user=self.user).exists())
        self.assertEqual(c.post(f"{BASE}p1/enroll/", {"confirm_18": True}, format="json").status_code, 201)

    def test_drop_saved_removes_learner_membership_but_keeps_staff_role(self):
        self.signup(self.user)
        CohortMember.objects.create(cohort=self.ca, user=self.user, role="instructor")
        e = ProgramEnrollment.objects.get(user=self.user, cohort=self.ca)
        e.status = "dropped"
        e.save()
        roles = list(CohortMember.objects.filter(user=self.user, cohort=self.ca).values_list("role", flat=True))
        self.assertEqual(roles, ["instructor"])
