import re
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase

from .models import FeatureDefinition, Package, PackageFeature
from .seed_registry import ALIASES, FREE_PACKAGE_CODE, P27_KEYS, REGISTRY, W1_KEYS, W2_KEYS

PACK = Path(__file__).resolve().parents[3] / "docs" / "kiro-pack" / "P13B_ENTITLEMENT_ENGINE.md"
KEY = re.compile(r"`([a-z_]+(?:\.[a-z_]+)+)`")


def pack_keys():
    """Keys from the A3 table (column 2) and the P14/P15 addendum (column 1)."""
    text = PACK.read_text(encoding="utf-8")
    a3 = text.split("### A3.", 1)[1].split("### A4.", 1)[0]
    addendum = text.split("## Addendum (P14/P15)", 1)[1].split("Go-live rule", 1)[0]
    keys = set()
    for chunk, column in ((a3, 2), (addendum, 1)):
        for line in chunk.splitlines():
            if line.startswith("|"):
                cells = line.split("|")
                if len(cells) > column:
                    keys.update(KEY.findall(cells[column]))
    return keys


def seed():
    call_command("seed_entitlement_registry", stdout=StringIO())


class RegistrySeedTests(TestCase):
    def test_every_key_names_an_enforcement_point(self):
        for row in REGISTRY:
            self.assertEqual(len(row), 7, row[0])
            self.assertTrue(row[6].strip(), f"{row[0]} has no enforcement point")

    def test_keys_are_unique(self):
        keys = [r[0] for r in REGISTRY]
        self.assertEqual(len(keys), len(set(keys)))

    def test_key_list_matches_pack_table(self):
        if not PACK.exists():
            self.skipTest("pack doc not present")
        # ops.mailboxes_max comes from the P20 pack (02_P20 A2/A7), not the P13B tables.
        # P27 keys come from plan P27-PLAN section 4, not the P13B tables.
        # W1 keys (REG-1) come from the P19, P20 and P21 packs, not the P13B tables.
        self.assertEqual({r[0] for r in REGISTRY} - {"ops.mailboxes_max"} - set(P27_KEYS) - set(W1_KEYS) - set(W2_KEYS), pack_keys())

    def test_p27_keys_seeded_with_safe_defaults(self):
        seed()
        rows = {k: FeatureDefinition.objects.get(key=k) for k in P27_KEYS}
        self.assertEqual((rows["review.items_per_day"].value_type, rows["review.items_per_day"].default_value), ("int", 10))
        self.assertIs(rows["cards.h5p"].default_value, False)
        self.assertIs(rows["cards.ink_story"].default_value, False)
        seed()  # idempotent
        self.assertEqual(FeatureDefinition.objects.filter(key__in=P27_KEYS).count(), 3)

    def test_w1_keys_seeded_off_for_every_package(self):
        seed()
        for key in W1_KEYS:
            row = FeatureDefinition.objects.get(key=key)
            self.assertEqual(row.value_type, "bool", key)
            self.assertIs(row.default_value, False, key)
            # Every package has a value and none is on, so no package gets the key by accident.
            values = [pf.value for pf in PackageFeature.objects.filter(feature=row)]
            self.assertTrue(values, key)
            self.assertTrue(all(v is False for v in values), key)
        seed()  # idempotent
        self.assertEqual(FeatureDefinition.objects.filter(key__in=W1_KEYS).count(), len(W1_KEYS))

    def test_w2_keys_seeded_off_for_every_package(self):
        seed()
        for key in W2_KEYS:
            row = FeatureDefinition.objects.get(key=key)
            self.assertEqual(row.value_type, "bool", key)
            self.assertIs(row.default_value, False, key)
            values = [pf.value for pf in PackageFeature.objects.filter(feature=row)]
            self.assertTrue(values, key)
            self.assertTrue(all(v is False for v in values), key)
        seed()  # idempotent
        self.assertEqual(FeatureDefinition.objects.filter(key__in=W2_KEYS).count(), len(W2_KEYS))

    def test_mailboxes_max_is_seeded_int(self):
        seed()
        row = FeatureDefinition.objects.get(key="ops.mailboxes_max")
        self.assertEqual((row.value_type, row.default_value), ("int", 5))

    def test_run_twice_gives_same_counts(self):
        seed()
        counts = (FeatureDefinition.objects.count(), Package.objects.count(), PackageFeature.objects.count())
        seed()
        self.assertEqual(counts, (FeatureDefinition.objects.count(), Package.objects.count(), PackageFeature.objects.count()))
        self.assertEqual(counts, (len(REGISTRY), 1, len(REGISTRY)))

    def test_every_feature_has_type_period_default_in_free_package(self):
        seed()
        package = Package.objects.get(code=FREE_PACKAGE_CODE)
        for feature in FeatureDefinition.objects.all():
            self.assertTrue(feature.value_type and feature.period)
            self.assertEqual(package.features.get(feature=feature).value, feature.default_value)

    def test_alias_matches_target(self):
        seed()
        for alias, target in ALIASES.items():
            a = FeatureDefinition.objects.get(key=alias)
            t = FeatureDefinition.objects.get(key=target)
            self.assertEqual((a.value_type, a.period, a.default_value), (t.value_type, t.period, t.default_value))

    def test_admin_edit_is_kept(self):
        seed()
        FeatureDefinition.objects.filter(key="ai.masar.messages_per_day").update(default_value=7, name="Edited")
        seed()
        feature = FeatureDefinition.objects.get(key="ai.masar.messages_per_day")
        self.assertEqual((feature.default_value, feature.name), (7, "Edited"))

    def test_active_package_is_not_changed(self):
        seed()
        Package.objects.filter(code=FREE_PACKAGE_CODE).update(status="active")
        PackageFeature.objects.filter(feature__key="courses.free").delete()
        seed()
        self.assertFalse(PackageFeature.objects.filter(feature__key="courses.free").exists())

    def test_no_price_fields(self):
        # Concrete fields only: prices live in PackagePrice (P13C T2), reached by the reverse name.
        names = {f.name for f in Package._meta.concrete_fields} | {f.name for f in FeatureDefinition._meta.concrete_fields}
        self.assertFalse({n for n in names if "price" in n or "amount" in n})
