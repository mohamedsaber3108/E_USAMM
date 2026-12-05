"""EDU-SEC-11 follow-up (#68 review lows): failures that used to vanish are now logged."""

from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.courses.models import Course, CourseCategory
from api.payments.models import Order, Refund

User = get_user_model()


class RefundLedgerFailureIsLoggedAtError(TestCase):
    def setUp(self):
        user = User.objects.create_user(email="r@test.com", password="pw12345!")
        teacher = User.objects.create_user(email="t@test.com", password="pw12345!")
        category = CourseCategory.objects.create(name="Lows", slug="lows")
        course = Course.objects.create(
            title="Lows", slug="lows", description="d", category=category, instructor=teacher,
            status="published", duration_hours=1, pricing_type="one_time", price=Decimal("100.00"), currency="EGP",
        )
        self.order = Order.objects.create(user=user, item_type="course", course=course, amount=Decimal("100.00"),
                                          currency="EGP", provider="manual", status="paid")
        self.refund = Refund.objects.create(order=self.order, amount_minor=10000, currency="EGP",
                                            reason="test", requested_by=user, status="approved")

    def test_ledger_failure_logs_error_and_the_refund_still_completes(self):
        with mock.patch("api.payments.ledger.LedgerService.record_refund", side_effect=RuntimeError("ledger down")), \
                self.assertLogs("api.payments.models", level="ERROR") as logs:
            self.refund.mark_completed(provider_refund_id="p-1")
        self.refund.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.refund.status, "completed")
        self.assertIn(self.order.status, ("refunded", "partially_refunded"))
        self.assertIn("ledger entries were not posted", "\n".join(logs.output))


class AiContextLookupFailuresAreLogged(TestCase):
    def test_missing_course_card_and_previous_card_lookups_log_at_debug(self):
        from services.ai_context import AIContextService

        with self.assertLogs("services.ai_context", level="DEBUG") as logs:
            self.assertIsNone(AIContextService.get_course_context(987654))
            self.assertIsNone(AIContextService.get_card_context(987654))
            self.assertEqual(AIContextService.get_previous_cards(987654), [])
        self.assertEqual(sum("lookup failed" in line for line in logs.output), 3)
