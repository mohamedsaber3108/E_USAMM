"""P13C T1: catalogue and display fields."""

from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import FeatureDefinition, Package, PackageFeature


class CatalogFieldDefaultsTests(TestCase):
    def test_feature_defaults_keep_old_rows_valid(self):
        f = FeatureDefinition.objects.create(key="old.feature", name="Old")
        f.full_clean()
        self.assertEqual(f.name_ar, "")
        self.assertEqual(f.description_ar, "")
        self.assertFalse(f.is_public)
        self.assertTrue(f.is_active)
        self.assertEqual(f.where_enforced, [])

    def test_package_defaults_keep_old_rows_valid(self):
        p = Package.objects.create(code="old", name="Old")
        p.full_clean()
        self.assertEqual(p.kind, "plan")
        self.assertEqual(p.badge, "")
        self.assertEqual(p.sort_order, 0)
        self.assertEqual(p.name_ar, "")
        self.assertEqual(p.description, "")

    def test_where_enforced_lists_are_independent(self):
        a = FeatureDefinition.objects.create(key="a", name="A")
        b = FeatureDefinition.objects.create(key="b", name="B")
        a.where_enforced.append("x")
        self.assertEqual(b.where_enforced, [])

    def test_new_version_copies_display_fields(self):
        p = Package.objects.create(
            code="pro", name="Pro", name_ar="برو", description="d", description_ar="و",
            kind="addon", badge="Best", sort_order=3, status="active",
        )
        v2 = p.new_version()
        self.assertEqual(
            (v2.name_ar, v2.description, v2.description_ar, v2.kind, v2.badge, v2.sort_order, v2.status),
            ("برو", "d", "و", "addon", "Best", 3, "draft"),
        )


class FeatureKeyTests(TestCase):
    def test_key_can_change_while_unused(self):
        f = FeatureDefinition.objects.create(key="k1", name="K")
        f.key = "k2"
        f.save()
        f.refresh_from_db()
        self.assertEqual(f.key, "k2")

    def test_key_cannot_change_once_a_package_uses_it(self):
        f = FeatureDefinition.objects.create(key="k1", name="K")
        PackageFeature.objects.create(package=Package.objects.create(code="p", name="P"), feature=f, value=True)
        f.key = "k2"
        with self.assertRaises(ValidationError):
            f.save()
        with self.assertRaises(ValidationError):
            f.full_clean()
        f.refresh_from_db()
        self.assertEqual(f.key, "k1")

    def test_other_fields_can_change_when_used(self):
        f = FeatureDefinition.objects.create(key="k1", name="K")
        PackageFeature.objects.create(package=Package.objects.create(code="p", name="P"), feature=f, value=True)
        f.name_ar = "ك"
        f.save()
        f.refresh_from_db()
        self.assertEqual(f.name_ar, "ك")


class PublicFeatureListTests(TestCase):
    def test_inactive_and_private_features_are_hidden(self):
        FeatureDefinition.objects.create(key="shown", name="S", is_public=True, is_active=True)
        FeatureDefinition.objects.create(key="inactive", name="I", is_public=True, is_active=False)
        FeatureDefinition.objects.create(key="private", name="P", is_public=False, is_active=True)
        keys = list(FeatureDefinition.public_features().values_list("key", flat=True))
        self.assertEqual(keys, ["shown"])
