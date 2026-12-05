from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase

from api.admin_ai import flags
from api.billing.models import FeatureDefinition, Package, PackageFeature


class ModelTests(TestCase):
    def setUp(self):
        self.f1 = FeatureDefinition.objects.create(key="ai.messages_per_day", name="AI", value_type="int", period="day", default_value=50)
        self.f2 = FeatureDefinition.objects.create(key="sim.access", name="Sim")

    def test_create_and_read(self):
        self.assertEqual(FeatureDefinition.objects.get(key="sim.access").default_value, False)
        self.assertEqual(self.f1.default_value, 50)
        p = Package.objects.create(code="pro", name="Pro")
        pf = PackageFeature.objects.create(package=p, feature=self.f1, value=200)
        self.assertEqual(PackageFeature.objects.get(pk=pf.pk).value, 200)
        self.assertEqual((p.status, p.version), ("draft", 1))
        self.assertEqual(str(p), "pro v1")

    def test_feature_key_unique(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FeatureDefinition.objects.create(key="sim.access", name="Dup")

    def test_package_code_version_unique_but_other_version_ok(self):
        Package.objects.create(code="pro", name="Pro")
        Package.objects.create(code="pro", version=2, name="Pro")
        Package.objects.create(code="plus", name="Plus")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Package.objects.create(code="pro", version=1, name="Dup")

    def test_package_feature_unique_per_package(self):
        p = Package.objects.create(code="pro", name="Pro")
        PackageFeature.objects.create(package=p, feature=self.f1, value=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PackageFeature.objects.create(package=p, feature=self.f1, value=2)

    def test_draft_package_can_be_edited(self):
        p = Package.objects.create(code="pro", name="Pro")
        pf = PackageFeature.objects.create(package=p, feature=self.f1, value=1)
        pf.value = 5
        pf.save()
        pf.refresh_from_db()
        self.assertEqual(pf.value, 5)
        pf.delete()
        self.assertFalse(PackageFeature.objects.exists())

    def test_active_package_feature_cannot_be_changed_added_or_deleted(self):
        p = Package.objects.create(code="pro", name="Pro")
        pf = PackageFeature.objects.create(package=p, feature=self.f1, value=1)
        p.status = "active"
        p.save()
        pf.value = 9
        with self.assertRaises(ValidationError):
            pf.save()
        with self.assertRaises(ValidationError):
            pf.clean()
        with self.assertRaises(ValidationError):
            PackageFeature.objects.create(package=p, feature=self.f2, value=True)
        with self.assertRaises(ValidationError):
            pf.delete()
        pf.refresh_from_db()
        self.assertEqual(pf.value, 1)

    def test_stale_in_memory_package_status_does_not_bypass(self):
        p = Package.objects.create(code="pro", name="Pro")
        pf = PackageFeature.objects.create(package=p, feature=self.f1, value=1)
        Package.objects.filter(pk=p.pk).update(status="active")
        self.assertEqual(pf.package.status, "draft")  # cached copy is stale
        with self.assertRaises(ValidationError):
            pf.save()

    def test_archived_package_is_not_frozen(self):
        p = Package.objects.create(code="pro", name="Pro", status="archived")
        PackageFeature.objects.create(package=p, feature=self.f1, value=1)

    def test_new_version_copies_features_into_draft(self):
        p = Package.objects.create(code="pro", name="Pro", status="active")
        Package.objects.filter(pk=p.pk).update(status="draft")
        PackageFeature.objects.create(package=p, feature=self.f1, value=1)
        PackageFeature.objects.create(package=p, feature=self.f2, value=True)
        Package.objects.filter(pk=p.pk).update(status="active")
        p.refresh_from_db()
        v2 = p.new_version()
        self.assertEqual((v2.code, v2.version, v2.status), ("pro", 2, "draft"))
        self.assertEqual({(x.feature.key, x.value) for x in v2.features.all()}, {("ai.messages_per_day", 1), ("sim.access", True)})
        # the copy is editable, the original is not
        copy = v2.features.get(feature=self.f1)
        copy.value = 7
        copy.save()
        self.assertEqual(p.features.get(feature=self.f1).value, 1)
        # version numbers keep rising, also from an old version
        self.assertEqual(p.new_version().version, 3)

    def test_new_version_of_empty_package(self):
        v2 = Package.objects.create(code="empty", name="E").new_version()
        self.assertEqual(v2.features.count(), 0)


class AdminTests(TestCase):
    def test_admin_is_read_only(self):
        user = get_user_model().objects.create_superuser(email="root@example.com", password="x" * 12)
        request = RequestFactory().get("/")
        request.user = user
        for model in (FeatureDefinition, Package, PackageFeature):
            ma = admin.site._registry[model]
            self.assertTrue(ma.has_view_permission(request))
            self.assertFalse(ma.has_add_permission(request))
            self.assertFalse(ma.has_change_permission(request))
            self.assertFalse(ma.has_delete_permission(request))


class FlagTests(TestCase):
    def test_setting_defaults_to_false(self):
        self.assertIs(settings.ENTITLEMENTS_ENFORCE, False)

    def test_module_flag_defaults_off(self):
        self.assertIs(flags.DEFAULTS["entitlements.enforce"], False)
        self.assertFalse(flags.is_enabled("entitlements.enforce"))
