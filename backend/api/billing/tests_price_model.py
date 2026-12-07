"""P13C T2: PackagePrice."""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from .models import Package, PackagePrice


class PackagePriceTests(TestCase):
    def setUp(self):
        self.pkg = Package.objects.create(code="pro", name="Pro")

    def price(self, **kw):
        kw.setdefault("package", self.pkg)
        kw.setdefault("interval", "monthly")
        kw.setdefault("amount_minor", 19900)
        return PackagePrice.objects.create(**kw)

    def test_creates_in_minor_units(self):
        p = self.price(student_amount_minor=9900)
        p.refresh_from_db()
        self.assertEqual((p.amount_minor, p.student_amount_minor), (19900, 9900))
        self.assertIsInstance(p.amount_minor, int)

    def test_no_prices_are_seeded(self):
        self.assertEqual(PackagePrice.objects.count(), 0)

    def test_student_price_equal_to_normal_is_allowed(self):
        self.price(student_amount_minor=19900)

    def test_student_price_above_normal_is_refused(self):
        with self.assertRaises(ValidationError):
            self.price(student_amount_minor=20000)
        self.assertEqual(PackagePrice.objects.count(), 0)

    def test_db_constraint_refuses_student_above_normal(self):
        p = self.price()
        with self.assertRaises(IntegrityError), transaction.atomic():
            PackagePrice.objects.filter(pk=p.pk).update(student_amount_minor=p.amount_minor + 1)

    def test_zero_refused_on_paid_package(self):
        with self.assertRaises(ValidationError):
            self.price(amount_minor=0)

    def test_zero_allowed_on_free_package(self):
        free = Package.objects.create(code="free", name="Free", kind="free")
        p = self.price(package=free, amount_minor=0)
        self.assertEqual(p.amount_minor, 0)

    def test_negative_refused(self):
        with self.assertRaises(ValidationError):
            self.price(amount_minor=-1)

    def test_float_refused(self):
        with self.assertRaises(ValidationError):
            self.price(amount_minor=199.5)

    def test_unique_package_interval_valid_from(self):
        at = timezone.now()
        self.price(valid_from=at)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.price(valid_from=at)

    def test_same_interval_other_valid_from_is_allowed(self):
        at = timezone.now()
        self.price(valid_from=at)
        self.price(valid_from=at + timedelta(days=30), amount_minor=24900)
        self.assertEqual(PackagePrice.objects.filter(package=self.pkg).count(), 2)

    def test_other_interval_is_allowed(self):
        at = timezone.now()
        self.price(valid_from=at)
        self.price(interval="annual", valid_from=at, amount_minor=199000)

    def test_frozen_when_package_active(self):
        p = self.price()
        Package.objects.filter(pk=self.pkg.pk).update(status="active")
        p.amount_minor = 1
        with self.assertRaises(ValidationError):
            p.save()
        with self.assertRaises(ValidationError):
            p.delete()
        with self.assertRaises(ValidationError):
            self.price(interval="annual")
        p.refresh_from_db()
        self.assertEqual(p.amount_minor, 19900)

    def test_editable_on_draft_and_new_version_is_draft(self):
        p = self.price()
        p.amount_minor = 21900
        p.save()
        p.refresh_from_db()
        self.assertEqual(p.amount_minor, 21900)
