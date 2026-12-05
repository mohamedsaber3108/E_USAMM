"""T-21b monthly report: staff only, numbers only, nothing sent."""

import json
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment, Domain
from api.payments.models import Order

User = get_user_model()
URL = "/api/v1/admin/monthly-report/"
PASSWORD = "Str0ng-Test-Pass!42"


class MonthlyReportTests(TestCase):
    def setUp(self):
        # No Redis in tests: Course post_save signals enqueue jobs via django_rq.
        p = patch("django_rq.get_queue")
        p.start()
        self.addCleanup(p.stop)
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="secret.learner@t.com", password=PASSWORD)
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        cat = CourseCategory.objects.create(name="Tech", slug="tech", domain=domain)
        self.course = Course.objects.create(
            title="Report Course", slug="rc", description="d", category=cat,
            instructor=self.staff, status="published", duration_hours=2,
            pricing_type="one_time", price=Decimal("250"), currency="EGP",
        )
        self.client = APIClient()
        # The report counts by Cairo month; near midnight UTC the UTC month differs, so use local time.
        self.now = timezone.localtime(timezone.now())

    def _enrol(self, **kw):
        return CourseEnrollment.objects.create(user=self.learner, course=self.course, **kw)

    def test_anonymous_401_and_learner_403(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_staff_gets_counts_for_this_month(self):
        self._enrol(status="completed", completed_at=self.now)
        Order.objects.create(
            user=self.learner, item_type="course", course=self.course,
            amount=Decimal("250"), currency="EGP", status="paid", paid_at=self.now,
        )
        self.client.force_authenticate(self.staff)
        r = self.client.get(URL, {"year": self.now.year, "month": self.now.month})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["period"], f"{self.now.year:04d}-{self.now.month:02d}")
        self.assertEqual(r.data["learning"]["new_enrolments"], 1)
        self.assertEqual(r.data["learning"]["completions"], 1)
        self.assertEqual(r.data["sales"]["paid_orders"], 1)
        self.assertEqual(r.data["sales"]["revenue_minor_by_currency"], {"EGP": 25000})
        self.assertEqual(r.data["top_courses"][0]["enrolments"], 1)

    def test_other_month_is_not_counted(self):
        e = self._enrol()
        CourseEnrollment.objects.filter(pk=e.pk).update(enrolled_at=self.now - timedelta(days=400))
        self.client.force_authenticate(self.staff)
        r = self.client.get(URL)
        self.assertEqual(r.data["learning"]["new_enrolments"], 0)
        self.assertEqual(r.data["top_courses"], [])

    def test_no_personal_data_in_output(self):
        self._enrol()
        self.client.force_authenticate(self.staff)
        body = json.dumps(self.client.get(URL).data)
        self.assertNotIn("secret.learner", body)
        self.assertNotIn("@", body)

    def test_bad_params_return_400(self):
        self.client.force_authenticate(self.staff)
        for q in ({"month": 13}, {"month": "x"}, {"year": 1999}):
            self.assertEqual(self.client.get(URL, q).status_code, 400, q)

    def test_command_prints_json_and_sends_no_mail(self):
        self._enrol()
        out = StringIO()
        call_command("monthly_report", year=self.now.year, month=self.now.month, stdout=out)
        data = json.loads(out.getvalue())
        self.assertEqual(data["learning"]["new_enrolments"], 1)
        self.assertEqual(mail.outbox, [])

    def test_december_range_ends_at_next_january_in_site_time(self):
        from api.admin_ai.monthly_report import month_range

        start, end = month_range(2026, 12)
        self.assertEqual((start.year, start.month, start.day), (2026, 12, 1))
        self.assertEqual((end.year, end.month, end.day), (2027, 1, 1))
        self.assertEqual(str(start.tzinfo), "Africa/Cairo")

    def test_month_edges_follow_cairo_time(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        cairo = ZoneInfo("Africa/Cairo")
        last_minute = datetime(2026, 10, 31, 23, 59, tzinfo=cairo)  # still October in Cairo
        first_minute = datetime(2026, 11, 1, 0, 1, tzinfo=cairo)  # already November in Cairo
        a = self._enrol(status="completed", completed_at=last_minute)
        CourseEnrollment.objects.filter(pk=a.pk).update(enrolled_at=last_minute)
        Order.objects.create(user=self.learner, item_type="course", course=self.course,
                             amount=Decimal("250"), currency="EGP", status="paid", paid_at=last_minute)
        Order.objects.create(user=self.learner, item_type="course", course=self.course,
                             amount=Decimal("250"), currency="EGP", status="refunded", paid_at=first_minute)
        self.client.force_authenticate(self.staff)
        october = self.client.get(URL, {"year": 2026, "month": 10}).data
        november = self.client.get(URL, {"year": 2026, "month": 11}).data
        self.assertEqual(october["learning"]["new_enrolments"], 1)
        self.assertEqual(october["learning"]["completions"], 1)
        self.assertEqual(october["sales"]["paid_orders"], 1)
        self.assertEqual(november["learning"]["completions"], 0)
        self.assertEqual(november["sales"]["paid_orders"], 1)  # refunded later, still paid in November

    def test_completed_refunds_are_reported(self):
        from api.payments.models import Refund

        order = Order.objects.create(user=self.learner, item_type="course", course=self.course,
                                     amount=Decimal("250"), currency="EGP", status="partially_refunded",
                                     paid_at=self.now)
        Refund.objects.create(order=order, amount_minor=5000, currency="EGP", status="completed")
        Refund.objects.create(order=order, amount_minor=999, currency="EGP", status="requested")
        self.client.force_authenticate(self.staff)
        sales = self.client.get(URL).data["sales"]
        self.assertEqual(sales["refunds_minor_by_currency"], {"EGP": 5000})
        self.assertEqual(sales["paid_orders"], 1)
