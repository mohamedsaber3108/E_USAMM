"""C2 (P20-A1 T7): the remaining segment rules."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from api.courses.models import AssessmentAttempt, Course, CourseAssessment, CourseCategory
from api.payments.models import Order
from api.programs.models import Program, ProgramEnrollment, ProgramSession
from api.programs.models_cohort import Cohort
from api.programs.models_session import SessionAttendance
from services import segments

User = get_user_model()
NOW = timezone.now()


def mk(n, **kw):
    return User.objects.create_user(email=f"c2s{n}@example.test", password="pw-not-secret-1", **kw)


def who(definition):
    return set(segments.build_queryset(definition, NOW).values_list("email", flat=True))


def e(n):
    return f"c2s{n}@example.test"


def order(user, status, hours_ago):
    o = Order.objects.create(user=user, item_type="course", amount=Decimal("10.00"), currency="EGP", status=status)
    Order.objects.filter(pk=o.pk).update(created_at=NOW - timedelta(hours=hours_ago))
    return o


class RemainingSegmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = [mk(i) for i in range(1, 7)]
        cls.staff = mk(9, is_staff=True)

    def test_payment_failed_uses_window_and_ignores_other_states(self):
        order(self.u[0], "failed", 24)
        order(self.u[1], "failed", 24 * 40)  # too old
        order(self.u[2], "paid", 24)
        self.assertEqual(who({"kind": "payment_failed"}), {e(1)})
        self.assertEqual(who({"kind": "payment_failed", "days": 60}), {e(1), e(2)})

    def test_abandoned_checkout_needs_age_and_no_later_payment(self):
        order(self.u[0], "pending", 48)  # abandoned
        order(self.u[1], "pending", 1)  # too fresh
        order(self.u[2], "pending", 48)
        order(self.u[2], "paid", 24)  # paid afterwards: not abandoned
        order(self.u[3], "cancelled", 48)
        order(self.u[4], "paid", 48)
        self.assertEqual(who({"kind": "abandoned_checkout"}), {e(1), e(4)})
        self.assertEqual(who({"kind": "abandoned_checkout", "hours": 1}), {e(1), e(2), e(4)})

    def test_low_quiz_scores(self):
        cat = CourseCategory.objects.create(name="C", slug="c")
        course = Course.objects.create(title="T", slug="t", category=cat, instructor=self.staff,
                                       status="published", duration_hours=1)
        a = CourseAssessment.objects.create(course=course)

        def attempt(user, score, status="submitted", days_ago=1, n=1):
            r = AssessmentAttempt.objects.create(user=user, assessment=a, attempt_number=n, status=status,
                                                 score=score, submitted_at=NOW - timedelta(days=days_ago))
            return r

        attempt(self.u[0], 30)
        attempt(self.u[1], 80)
        attempt(self.u[2], 30, status="in_progress")  # not finished
        attempt(self.u[3], 30, days_ago=60)  # too old
        self.assertEqual(who({"kind": "low_quiz_scores"}), {e(1)})
        self.assertEqual(who({"kind": "low_quiz_scores", "max_score": 90}), {e(1), e(2)})

    def _session(self, program, order_no, days_ago, **kw):
        return ProgramSession.objects.create(program=program, order=order_no, title_en=f"S{order_no}",
                                             starts_at=NOW - timedelta(days=days_ago), **kw)

    def test_missed_sessions_counts_marked_absences_only(self):
        p = Program.objects.create(slug="ms", title_en="P")
        s1, s2 = self._session(p, 1, 2), self._session(p, 2, 3)
        cancelled = self._session(p, 3, 4, is_cancelled=True)
        old = self._session(p, 4, 90)
        for s in (s1, s2):
            SessionAttendance.objects.create(session=s, user=self.u[0], status="absent")
        SessionAttendance.objects.create(session=s1, user=self.u[1], status="absent")
        SessionAttendance.objects.create(session=s2, user=self.u[2], status="present")
        SessionAttendance.objects.create(session=cancelled, user=self.u[3], status="absent")
        SessionAttendance.objects.create(session=old, user=self.u[4], status="absent")
        self.assertEqual(who({"kind": "missed_sessions"}), {e(1), e(2)})
        self.assertEqual(who({"kind": "missed_sessions", "min_missed": 2}), {e(1)})
        # automations.py uses a segment as a subquery: the annotated rule must still work there
        sub = segments.build_queryset({"kind": "missed_sessions"}, NOW).values("pk")
        self.assertEqual(User.objects.filter(pk__in=sub).count(), 2)

    def test_by_program_and_by_cohort(self):
        p, q = Program.objects.create(slug="pa", title_en="A"), Program.objects.create(slug="pb", title_en="B")
        c = Cohort.objects.create(program=p, name="C", status="running")
        ProgramEnrollment.objects.create(user=self.u[0], program=p, cohort=c)
        ProgramEnrollment.objects.create(user=self.u[1], program=p, status="dropped", cohort=c)
        ProgramEnrollment.objects.create(user=self.u[2], program=q)
        self.assertEqual(who({"kind": "by_program", "program_id": p.pk}), {e(1)})
        self.assertEqual(who({"kind": "by_cohort", "cohort_id": c.pk}), {e(1)})
        self.assertEqual(who({"kind": "by_program", "program_id": q.pk}), {e(3)})

    def test_each_new_rule_is_one_query_and_staff_never_match(self):
        order(self.staff, "failed", 1)
        for d in ({"kind": "payment_failed"}, {"kind": "abandoned_checkout"}, {"kind": "low_quiz_scores"},
                  {"kind": "missed_sessions"}, {"kind": "by_program", "program_id": 1},
                  {"kind": "by_cohort", "cohort_id": 1}):
            with self.assertNumQueries(1):
                self.assertNotIn(self.staff.email, list(segments.build_queryset(d, NOW).values_list("email", flat=True)))
            with self.assertNumQueries(1):
                segments.count(d, NOW)

    def test_bad_params_are_refused_and_defaults_filled(self):
        for bad in ({"kind": "payment_failed", "days": 0}, {"kind": "abandoned_checkout", "hours": 100000},
                    {"kind": "low_quiz_scores", "max_score": 101}, {"kind": "missed_sessions", "min_missed": True},
                    {"kind": "by_program"}, {"kind": "by_cohort", "cohort_id": "1; x"}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                segments.validate_definition(bad)
        self.assertEqual(segments.validate_definition({"kind": "missed_sessions"}),
                         {"kind": "missed_sessions", "min_missed": 1, "days": 30})
