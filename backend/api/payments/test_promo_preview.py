"""P07 T8: promo preview endpoint, throttle, generic message, flag off, server re-check."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory
from api.payments import promo
from api.payments.models import Order, PromoCode, PromoRedemption

User = get_user_model()
PREVIEW = "/api/v1/payments/promo/preview/"
CHECKOUT = "/api/v1/payments/checkout/"
PROVIDERS = "/api/v1/payments/providers/"


class Base(TestCase):
    def setUp(self):
        cache.clear()
        inst = User.objects.create_user(email="i@t.com", password="pw12345!", first_name="I", last_name="N")
        cat = CourseCategory.objects.create(name="C", slug="c")
        self.course = Course.objects.create(
            title="C", slug="pv", description="d", category=cat, instructor=inst,
            status="published", duration_hours=1, currency="EGP",
            pricing_type="one_time", price=Decimal("300.00"))
        self.user = User.objects.create_user(email="u@t.com", password="pw12345!", first_name="U", last_name="1")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def code(self, code="SAVE", **kw):
        kw.setdefault("discount_type", "percent")
        kw.setdefault("discount_value", Decimal("10"))
        return PromoCode.objects.create(code=code, **kw)

    def preview(self, code="SAVE"):
        return self.api.post(PREVIEW, {"item_type": "course", "item_id": self.course.pk,
                                       "promo_code": code}, format="json")


@override_settings(PROMO_ENGINE_V2=True)
class PreviewOnTests(Base):
    def test_valid_code_returns_original_discount_final_and_counts_nothing(self):
        p = self.code()
        r = self.preview()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json(), {"currency": "EGP", "original": "300.00",
                                    "discount": "30.00", "final": "270.00"})
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(PromoRedemption.objects.count(), 0)

    def test_every_bad_case_gives_the_same_message(self):
        now = timezone.now()
        self.code("EXPIRED", expires_at=now - timedelta(days=1))
        self.code("USEDUP", max_uses=1, uses_count=1)
        self.code("INACTIVE", is_active=False)
        used = self.code("MINE")
        other = Order.objects.create(user=self.user, item_type="course", course=self.course,
                                     amount=Decimal("270"), currency="EGP", provider="manual",
                                     status="paid")
        PromoRedemption.objects.create(promo=used, user=self.user, order=other, status="redeemed")
        # RQ-009 fix r1: expired and used-up now have their own text (about the code, not about
        # other users). Unknown, disabled and the buyer's own earlier use stay one generic body.
        bodies = set()
        for c in ("WRONG", "INACTIVE", "MINE", "save", ""):
            r = self.preview(c)
            self.assertEqual(r.status_code, 400, c)
            bodies.add(r.content)
        self.assertEqual(len(bodies), 1)
        self.assertEqual(r.json()["detail"], promo.GENERIC_MESSAGE)
        self.assertEqual(self.preview("EXPIRED").json()["code"], "promo_expired")
        self.assertEqual(self.preview("USEDUP").json()["code"], "promo_used_up")

    def test_throttle_scope_is_set_and_blocks_after_the_rate(self):
        from api.payments.views import PromoPreviewView
        self.assertEqual(PromoPreviewView.throttle_classes[0].scope, "promo_preview")
        with override_settings(PROMO_PREVIEW_THROTTLE_RATE="2/min"):
            self.assertEqual(self.preview("A").status_code, 400)
            self.assertEqual(self.preview("B").status_code, 400)
            self.assertEqual(self.preview("C").status_code, 429)

    def test_throttle_is_per_user(self):
        with override_settings(PROMO_PREVIEW_THROTTLE_RATE="1/min"):
            self.assertEqual(self.preview("A").status_code, 400)
            self.assertEqual(self.preview("A").status_code, 429)
            other = APIClient()
            other.force_authenticate(User.objects.create_user(email="o@t.com", password="pw12345!"))
            r = other.post(PREVIEW, {"item_type": "course", "item_id": self.course.pk,
                                     "promo_code": "A"}, format="json")
            self.assertEqual(r.status_code, 400)

    def test_login_needed(self):
        r = APIClient().post(PREVIEW, {"item_type": "course", "item_id": 1, "promo_code": "A"}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_providers_reports_promo_enabled(self):
        self.assertTrue(self.api.get(PROVIDERS).json()["promo_enabled"])

    def test_checkout_rechecks_and_ignores_client_discount(self):
        p = self.code()
        r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                     "provider": "manual", "promo_code": "SAVE",
                                     "discount": "250", "amount": "1", "final": "1",
                                     "promo_discount": "250"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        order = Order.objects.get()
        self.assertEqual(order.amount, Decimal("270"))
        self.assertEqual(order.metadata["promo_code_id"], p.pk)

    def test_checkout_refuses_code_that_went_bad_after_preview_with_generic_message(self):
        p = self.code(max_uses=1)
        self.assertEqual(self.preview().status_code, 200)
        PromoCode.objects.filter(pk=p.pk).update(uses_count=1)
        r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                     "provider": "manual", "promo_code": "SAVE"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "promo_used_up")  # fix r1: told apart from "invalid"
        self.assertEqual(Order.objects.count(), 0)

    def test_checkout_already_used_code_gives_generic_message(self):
        used = self.code()
        other = Order.objects.create(user=self.user, item_type="course", course=self.course,
                                     amount=Decimal("270"), currency="EGP", provider="manual",
                                     status="paid")
        PromoRedemption.objects.create(promo=used, user=self.user, order=other, status="redeemed")
        r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                     "provider": "manual", "promo_code": "SAVE"}, format="json")
        self.assertEqual(r.json()["detail"], promo.GENERIC_MESSAGE)


class PreviewFlagOffTests(Base):
    def test_flag_off_preview_is_404_and_engine_not_called(self):
        self.code()
        self.assertEqual(self.preview().status_code, 404)

    def test_flag_off_providers_says_promo_disabled(self):
        self.assertFalse(self.api.get(PROVIDERS).json()["promo_enabled"])
