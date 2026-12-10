"""RQ-104c: bundle buyers keep access to the courses inside their bundle (flag entitlements.course_access ON)."""

from io import StringIO
from types import SimpleNamespace

from django.core.management import call_command

from api.bundles.models import Bundle, UserBundle
from api.courses import access_gate
from api.courses.models import CourseBundle, CourseEnrollment
from api.courses.tests_access_gate import GateBase, flag
from api.payments.models import Order


def make_bundle(course):
    # Bundle.save() reads m2m rows before the first insert, so a new row must skip save (model quirk, unchanged).
    Bundle.objects.bulk_create([Bundle(name="B", slug="b", description="d")])
    b = Bundle.objects.get(slug="b")
    b.courses.add(course)
    return b


class BundleAccessTests(GateBase):
    def setUp(self):
        super().setUp()
        flag(True)
        self.paid = self.course("one_time", "50")
        self.other = self.course("one_time", "50")
        # The content view needs an enrolment row; dropped is the state that loses access today.
        for c in (self.paid, self.other):
            CourseEnrollment.objects.create(user=self.learner, course=c, status="dropped")
        self.v2 = make_bundle(self.paid)
        self.old = CourseBundle.objects.create(title="Old", is_official=True)
        self.old.courses.add(self.paid)

    def decide(self, course, method="POST"):
        # A POST is a write: the dropped-owner read fallback does not apply, so this is real access.
        return access_gate.evaluate(SimpleNamespace(user=self.learner, method=method), course)

    def v2_order(self, status="paid", ids=None):
        return Order.objects.create(
            user=self.learner, item_type="bundle_v2", bundle_v2=self.v2, amount=50, status=status,
            metadata={"bundle_v2_course_ids": [self.paid.pk] if ids is None else ids},
        )

    def old_order(self, status="paid"):
        return Order.objects.create(user=self.learner, item_type="bundle", bundle=self.old, amount=50, status=status)

    def test_no_purchase_is_locked(self):
        self.assertEqual(self.content(self.paid).status_code, 403)

    def test_v2_bundle_buyer_reads_dropped_course_only_inside_bundle(self):
        self.v2_order()
        self.assertEqual(self.content(self.paid).status_code, 200)
        self.assertEqual(self.content(self.other).status_code, 403)  # only courses inside the bundle

    def test_v2_bundle_buyer_without_enrolment_row_is_allowed_by_helper(self):
        CourseEnrollment.objects.all().delete()
        self.v2_order()
        self.assertTrue(self.decide(self.paid).allowed)
        self.assertFalse(self.decide(self.other).allowed)

    def test_old_course_bundle_buyer_reads(self):
        self.old_order()
        self.assertEqual(self.content(self.paid).status_code, 200)

    def test_refunded_failed_pending_bundle_orders_do_not_grant(self):
        for status in ("refunded", "failed", "pending"):
            self.v2_order(status)
            self.old_order(status)
        self.assertEqual(self.content(self.paid).status_code, 403)

    def test_partially_refunded_still_counts(self):
        self.v2_order("partially_refunded")
        self.assertEqual(self.content(self.paid).status_code, 200)

    def test_course_removed_from_v2_bundle_later_keeps_access(self):
        self.v2_order()
        self.v2.courses.remove(self.paid)
        self.assertEqual(self.content(self.paid).status_code, 200)

    def test_course_added_to_v2_bundle_after_purchase_is_not_granted(self):
        self.v2_order(ids=[])
        self.assertEqual(self.content(self.paid).status_code, 403)

    def test_course_removed_from_old_bundle_loses_bundle_access(self):
        # shortcut documented: CourseBundle orders have no snapshot, so the live list decides.
        self.old_order()
        self.old.courses.remove(self.paid)
        self.assertEqual(self.content(self.paid).status_code, 403)

    def test_user_bundle_active_reads_cancelled_does_not(self):
        ub = UserBundle.objects.create(user=self.learner, bundle=self.v2, status="active")
        self.assertEqual(self.content(self.paid).status_code, 200)
        ub.status = "cancelled"
        ub.save()
        self.assertEqual(self.content(self.paid).status_code, 403)

    def test_bundle_buyer_writes_allowed(self):
        self.v2_order()
        self.assertTrue(self.decide(self.paid).allowed)

    def test_other_users_order_does_not_grant(self):
        Order.objects.create(user=self.teacher, item_type="bundle_v2", bundle_v2=self.v2, amount=50, status="paid",
                             metadata={"bundle_v2_course_ids": [self.paid.pk]})
        self.assertEqual(self.content(self.paid).status_code, 403)


class BundleReadinessTests(GateBase):
    def run_cmd(self):
        out = StringIO()
        call_command("check_course_access_readiness", stdout=out)
        return out.getvalue()

    def setUp(self):
        super().setUp()
        self.paid = self.course("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=self.paid, status="dropped")
        self.v2 = make_bundle(self.paid)

    def test_dropped_bundle_buyer_is_not_counted_as_losing_access(self):
        Order.objects.create(user=self.learner, item_type="bundle_v2", bundle_v2=self.v2, amount=50, status="paid",
                             metadata={"bundle_v2_course_ids": [self.paid.pk]})
        self.assertIn("would lose access, status=dropped: 0 users", self.run_cmd())

    def test_old_bundle_buyer_and_user_bundle_not_counted(self):
        old = CourseBundle.objects.create(title="Old", is_official=True)
        old.courses.add(self.paid)
        Order.objects.create(user=self.learner, item_type="bundle", bundle=old, amount=50, status="paid")
        self.assertIn("would lose access, status=dropped: 0 users", self.run_cmd())

    def test_user_bundle_not_counted(self):
        UserBundle.objects.create(user=self.learner, bundle=self.v2, status="active")
        self.assertIn("would lose access, status=dropped: 0 users", self.run_cmd())

    def test_refunded_bundle_order_is_counted_and_not_ready(self):
        Order.objects.create(user=self.learner, item_type="bundle_v2", bundle_v2=self.v2, amount=50, status="refunded",
                             metadata={"bundle_v2_course_ids": [self.paid.pk]})
        text = self.run_cmd()
        self.assertIn("would lose access, status=dropped: 1 users", text)
        self.assertTrue(text.strip().endswith("READY|no"))
