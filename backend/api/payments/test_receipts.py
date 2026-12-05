"""Receipt numbers and credit notes (ADR-P07-006, T12)."""
import threading
from datetime import datetime, timezone as dt_tz
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.test import TestCase, TransactionTestCase, override_settings

from api.courses.models import Course, CourseCategory
from api.payments import receipts
from api.payments.models import Order, Receipt, Refund

User = get_user_model()


def _make_order(n=1, amount="100.00"):
    user = User.objects.create_user(
        email=f"rc{n}@test.com", password="pw12345!", first_name="R", last_name="C")
    cat, _ = CourseCategory.objects.get_or_create(name="R", slug="r")
    course = Course.objects.create(
        title=f"R{n}", slug=f"rc-{n}", description="d", category=cat,
        instructor=user, status="published", duration_hours=1,
        currency="EGP", pricing_type="one_time", price=Decimal(amount))
    return Order.objects.create(
        user=user, item_type="course", course=course,
        amount=Decimal(amount), currency="EGP", provider="manual", status="pending")


def _paid(n=1, amount="100.00"):
    order = _make_order(n, amount)
    order.mark_paid(provider_reference=f"p{n}")
    order.refresh_from_db()
    return order


def _refund(order, minor):
    r = Refund.objects.create(order=order, amount_minor=minor, status="approved")
    r.mark_completed()
    return r


@override_settings(RECEIPTS_ENABLED=True)
class ReceiptTest(TestCase):
    def test_paying_issues_one_receipt_with_number_format(self):
        order = _paid()
        rc = Receipt.objects.get(order=order)
        self.assertRegex(rc.number, r"^E-R-\d{4}-\d{6}$")
        self.assertEqual(rc.kind, "receipt")
        self.assertEqual(rc.amount_minor, order.amount_minor)

    def test_paying_twice_gives_one_receipt(self):
        order = _paid()
        order.mark_paid(provider_reference="again")
        receipts.issue_receipt(order)
        self.assertEqual(Receipt.objects.filter(order=order).count(), 1)

    def test_sequence_counts_up_per_year_and_rolls_over(self):
        y24 = datetime(2026, 12, 31, 23, 59, tzinfo=dt_tz.utc)
        y27 = datetime(2027, 1, 1, 0, 1, tzinfo=dt_tz.utc)
        a = receipts.issue_receipt(_make_order(1), when=y24)
        b = receipts.issue_receipt(_make_order(2), when=y24)
        c = receipts.issue_receipt(_make_order(3), when=y27)
        self.assertEqual((a.number, b.number), ("E-R-2026-000001", "E-R-2026-000002"))
        self.assertEqual(c.number, "E-R-2027-000001")

    def test_number_never_reused_after_delete(self):
        when = datetime(2026, 5, 1, tzinfo=dt_tz.utc)
        a = receipts.issue_receipt(_make_order(1), when=when)
        Receipt.objects.filter(pk=a.pk).delete()  # queryset delete, as a test DB admin could
        b = receipts.issue_receipt(_make_order(2), when=when)
        self.assertEqual(a.number, "E-R-2026-000001")
        self.assertEqual(b.number, "E-R-2026-000002")

    def test_full_refund_makes_credit_note_linked_to_receipt(self):
        order = _paid()
        rc = Receipt.objects.get(order=order, kind="receipt")
        refund = _refund(order, order.amount_minor)
        cn = Receipt.objects.get(refund=refund)
        self.assertEqual(cn.kind, "credit_note")
        self.assertEqual(cn.original_id, rc.pk)
        self.assertEqual(cn.amount_minor, order.amount_minor)
        self.assertRegex(cn.number, r"^E-CN-\d{4}-\d{6}$")

    def test_partial_refunds_each_get_a_credit_note(self):
        order = _paid()
        r1 = _refund(order, 2500)
        r2 = _refund(order, 1000)
        self.assertEqual(Receipt.objects.get(refund=r1).amount_minor, 2500)
        self.assertEqual(Receipt.objects.get(refund=r2).amount_minor, 1000)
        self.assertEqual(Receipt.objects.filter(order=order, kind="credit_note").count(), 2)
        self.assertEqual(Receipt.objects.filter(order=order, kind="receipt").count(), 1)

    def test_completing_refund_twice_gives_one_credit_note(self):
        order = _paid()
        refund = _refund(order, 500)
        refund.mark_completed()
        receipts.issue_credit_note(refund)
        self.assertEqual(Receipt.objects.filter(refund=refund).count(), 1)

    def test_editing_history_is_refused(self):
        rc = Receipt.objects.get(order=_paid())
        for field, value in (("number", "E-R-2026-999999"), ("amount_minor", 1),
                             ("order_id", _make_order(9).pk), ("kind", "credit_note")):
            rc2 = Receipt.objects.get(pk=rc.pk)
            setattr(rc2, field, value)
            with self.assertRaises(ValueError, msg=field):
                rc2.save()
        rc.refresh_from_db()
        self.assertTrue(rc.number.startswith("E-R-"))

    def test_saving_unchanged_row_and_delete_behaviour(self):
        rc = Receipt.objects.get(order=_paid())
        rc.save()  # no change is allowed
        with self.assertRaises(ValueError):
            rc.delete()

    def test_credit_note_skipped_when_order_has_no_receipt(self):
        with override_settings(RECEIPTS_ENABLED=False):
            order = _paid()
        refund = _refund(order, 500)
        self.assertEqual(Receipt.objects.count(), 0)
        self.assertIsNone(receipts.issue_credit_note(refund))

    @override_settings(PLATFORM_CODE="X")
    def test_platform_code_setting_is_used(self):
        rc = receipts.issue_receipt(_make_order(1))
        self.assertTrue(rc.number.startswith("X-R-"))


class ReceiptFlagOffTest(TestCase):
    def test_flag_default_is_off(self):
        from django.conf import settings
        self.assertFalse(settings.RECEIPTS_ENABLED)

    def test_flag_off_writes_nothing(self):
        order = _paid()
        _refund(order, 500)
        self.assertEqual(Receipt.objects.count(), 0)
        from api.payments.models import ReceiptCounter
        self.assertEqual(ReceiptCounter.objects.count(), 0)
        self.assertIsNone(receipts.issue_receipt(order))


@override_settings(RECEIPTS_ENABLED=True)
class ReceiptConcurrencyTest(TransactionTestCase):
    """Real row locks need Postgres; SQLite has no select_for_update."""

    def test_parallel_issue_gives_distinct_numbers(self):
        if connection.vendor != "postgresql":
            self.skipTest("needs PostgreSQL row locks")
        orders = [_make_order(i) for i in range(1, 9)]
        out, errors = [], []

        def work(order):
            try:
                out.append(receipts.issue_receipt(order, when=datetime(2026, 6, 1, tzinfo=dt_tz.utc)).number)
            except Exception as exc:  # collected so the main thread can fail
                errors.append(exc)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=work, args=(o,)) for o in orders]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(errors, [])
        self.assertEqual(sorted(out), [f"E-R-2026-{i:06d}" for i in range(1, 9)])
