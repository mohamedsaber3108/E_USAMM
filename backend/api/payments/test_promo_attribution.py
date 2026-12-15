"""D5 (P24-A4-T5): partner attribution. Flag PARTNER_ATTRIBUTION_ENABLED, default off."""
import os
from decimal import Decimal
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.payments import promo_attribution as pa
from api.payments.models import (
    Order, OrderAttribution, PartnerPromoLink, PromoCode, PromoPartner, PromoRedemption,
)

User = get_user_model()
BASE = "/api/v1/payments/admin/promo/partners/"


def _order(user, status="pending", amount=Decimal("100.00"), **kw):
    return Order.objects.create(
        user=user, item_type="course", amount=amount, amount_minor=int(amount * 100),
        status=status, **kw,
    )


@override_settings(PARTNER_ATTRIBUTION_ENABLED=True)
class AttributionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email="u@t.com", password="pw12345!")
        self.partner = PromoPartner.objects.create(name="Acme", slug="acme")
        self.promo = PromoCode.objects.create(code="ACME10", discount_type="percent", discount_value=10)
        PartnerPromoLink.objects.create(partner=self.partner, promo=self.promo)

    def _redeem_hold(self, order):
        return PromoRedemption.objects.create(
            promo=self.promo, user=self.user, order=order, status="held", discount_amount=Decimal("10")
        )

    def test_new_order_with_partner_code_is_attributed(self):
        o = _order(self.user)
        self._redeem_hold(o)
        a = OrderAttribution.objects.get(order=o)
        self.assertEqual((a.partner, a.promo, a.source), (self.partner, self.promo, "promo"))

    def test_paid_order_is_never_attributed_and_amount_never_changes(self):
        o = _order(self.user, status="paid", paid_at=timezone.now())
        self.assertIsNone(pa.attribute_order(o, partner=self.partner, source="link"))
        self._redeem_hold(o)
        self.assertFalse(OrderAttribution.objects.exists())
        o.refresh_from_db()
        self.assertEqual((o.amount, o.amount_minor), (Decimal("100.00"), 10000))

    def test_attribution_does_not_change_order_amount_or_status(self):
        o = _order(self.user)
        pa.attribute_order(o, partner=self.partner, source="link")
        o.refresh_from_db()
        self.assertEqual((o.amount, o.amount_minor, o.status), (Decimal("100.00"), 10000, "pending"))

    def test_attribution_written_once(self):
        o = _order(self.user)
        other = PromoPartner.objects.create(name="Other", slug="other")
        first = pa.attribute_order(o, partner=self.partner, source="link")
        second = pa.attribute_order(o, partner=other, source="link")
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(second.partner, self.partner)

    def test_code_without_partner_and_inactive_partner_not_attributed(self):
        plain = PromoCode.objects.create(code="PLAIN", discount_type="percent", discount_value=5)
        o = _order(self.user)
        self.assertIsNone(pa.attribute_order(o, promo=plain))
        self.partner.is_active = False
        self.partner.save()
        self.assertIsNone(pa.attribute_order(o, promo=self.promo))

    def test_report_sums_only_paid_revenue_per_partner(self):
        for status, amt in (("paid", "100.00"), ("paid", "50.50"), ("pending", "70.00")):
            paid_at = timezone.now() if status == "paid" else None
            order = _order(self.user, status=status, amount=Decimal(amt), paid_at=paid_at)
            OrderAttribution.objects.create(order=order, partner=self.partner, source="link")
        rows = pa.partner_report()
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            (rows[0]["orders"], rows[0]["paid_orders"], rows[0]["revenue_minor"]), (3, 2, 15050)
        )


class FlagOffTests(TestCase):
    def test_flag_off_no_attribution_and_404(self):
        self.assertFalse(pa.enabled())
        user = User.objects.create_user(email="u@t.com", password="pw12345!")
        partner = PromoPartner.objects.create(name="Acme", slug="acme")
        promo = PromoCode.objects.create(code="ACME10", discount_type="percent", discount_value=10)
        PartnerPromoLink.objects.create(partner=partner, promo=promo)
        o = _order(user)
        PromoRedemption.objects.create(promo=promo, user=user, order=o, status="held")
        self.assertIsNone(pa.attribute_order(o, partner=partner, source="link"))
        self.assertFalse(OrderAttribution.objects.exists())
        admin = User.objects.create_superuser(email="a@t.com", password="pw12345!")
        api = APIClient()
        api.force_authenticate(admin)
        self.assertEqual(api.get(BASE).status_code, 404)
        self.assertEqual(api.get(BASE + "report/").status_code, 404)
        self.assertEqual(api.post(BASE, {"name": "x", "slug": "x"}, format="json").status_code, 404)
        self.assertFalse(PromoPartner.objects.filter(slug="x").exists())


@override_settings(PARTNER_ATTRIBUTION_ENABLED=True)
class AdminApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_superuser(email="a@t.com", password="pw12345!")
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")
        self.api = APIClient()
        self.api.force_authenticate(self.admin)

    def test_anonymous_401_and_staff_without_code_403(self):
        self.assertEqual(APIClient().get(BASE).status_code, 401)
        c = APIClient()
        c.force_authenticate(self.staff)
        self.assertEqual(c.get(BASE).status_code, 403)
        self.assertEqual(c.post(BASE, {"name": "n", "slug": "n"}, format="json").status_code, 403)
        c.force_authenticate(self.learner)
        self.assertEqual(c.get(BASE).status_code, 403)

    def test_create_and_link_write_audit_rows(self):
        r = self.api.post(BASE, {"name": "Acme", "slug": "Acme"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data["slug"], "acme")
        self.assertTrue(AdminAuditLog.objects.filter(action="promo_partner_create").exists())
        promo = PromoCode.objects.create(code="A1", discount_type="percent", discount_value=10)
        r2 = self.api.post(f"{BASE}{r.data['id']}/link/", {"promo_id": promo.pk}, format="json")
        self.assertEqual(r2.status_code, 201, r2.content)
        self.assertTrue(AdminAuditLog.objects.filter(action="promo_partner_link").exists())
        again = self.api.post(f"{BASE}{r.data['id']}/link/", {"promo_id": promo.pk}, format="json")
        self.assertEqual(again.status_code, 400)

    def test_bad_input_and_duplicate_slug(self):
        self.assertEqual(self.api.post(BASE, {"name": "", "slug": "x"}, format="json").status_code, 400)
        self.api.post(BASE, {"name": "A", "slug": "a"}, format="json")
        self.assertEqual(self.api.post(BASE, {"name": "B", "slug": "a"}, format="json").status_code, 400)
        self.assertEqual(self.api.get(BASE + "report/?partner=abc").status_code, 400)

    def test_bad_slug_and_non_object_body_give_400(self):
        self.assertEqual(self.api.post(BASE, {"name": "A", "slug": "a b/!"}, format="json").status_code, 400)
        self.assertEqual(self.api.post(BASE, [1, 2], format="json").status_code, 400)
        p = PromoPartner.objects.create(name="Acme", slug="acme")
        self.assertEqual(self.api.post(f"{BASE}{p.pk}/link/", [1], format="json").status_code, 400)

    def test_link_race_gives_409(self):
        p = PromoPartner.objects.create(name="Acme", slug="acme")
        promo = PromoCode.objects.create(code="R1", discount_type="percent", discount_value=10)
        with mock.patch.object(PartnerPromoLink.objects, "create", side_effect=IntegrityError):
            r = self.api.post(f"{BASE}{p.pk}/link/", {"promo_id": promo.pk}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_report_endpoint_returns_rows(self):
        p = PromoPartner.objects.create(name="Acme", slug="acme")
        user = User.objects.create_user(email="u@t.com", password="pw12345!")
        OrderAttribution.objects.create(
            order=_order(user, status="paid", paid_at=timezone.now()), partner=p, source="link"
        )
        r = self.api.get(BASE + "report/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["results"][0]["revenue_minor"], 10000)


class FlagSettingTests(TestCase):
    def test_defined_and_default_off(self):
        self.assertTrue(hasattr(settings, "PARTNER_ATTRIBUTION_ENABLED"))
        self.assertFalse(settings.PARTNER_ATTRIBUTION_ENABLED)
        self.assertFalse(pa.enabled())

    @override_settings(PARTNER_ATTRIBUTION_ENABLED=True)
    def test_override_turns_on(self):
        self.assertTrue(pa.enabled())


class MigrationAdditiveTests(TestCase):
    def test_0018_only_creates_models(self):
        path = os.path.join(os.path.dirname(__file__), "migrations", "0018_partner_attribution.py")
        text = open(path, encoding="utf-8").read()
        self.assertIn("0017_promocode_hidden_scope_softdelete", text)
        self.assertEqual(text.count("migrations.CreateModel"), 3)
        for bad in ("RemoveField", "DeleteModel", "AlterField", "RenameField", "RunSQL", "RunPython"):
            self.assertNotIn(bad, text)
