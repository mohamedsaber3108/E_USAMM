"""P15 task 10: certification blueprint, mappings and coverage."""

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from api.knowledge.models import BlueprintMapping, CertificationBlueprint
from services.kb_blueprint import blueprint_coverage, blueprint_gaps


def _domains(*weights, target=None):
    out = []
    for i, w in enumerate(weights, start=1):
        d = {"code": f"D{i}", "name": f"Domain {i}", "weight": w}
        if target:
            d["target"] = target
        out.append(d)
    return out


class BlueprintTestBase(TestCase):
    def make(self, domains, code="X1"):
        return CertificationBlueprint.objects.create(
            vendor="V", exam_code=code, version="1", title="T", domains=domains
        )

    def ct(self, model="course"):
        return ContentType.objects.get(app_label="courses", model=model)

    def map(self, bp, code, obj_id, model="course"):
        return BlueprintMapping.objects.create(
            blueprint=bp, domain_code=code, content_type=self.ct(model), object_id=obj_id
        )


class WeightRulesTests(BlueprintTestBase):
    def test_weights_sum_100_accepted(self):
        self.make(_domains(50, 30, 20))

    def test_float_weights_accepted(self):
        self.make(_domains(33.3, 33.3, 33.4))

    def test_weights_not_100_rejected(self):
        for w in [(50, 30), (50, 30, 30), (100, 1)]:
            with self.assertRaises(ValidationError, msg=str(w)):
                self.make(_domains(*w))

    def test_bad_domain_shapes_rejected(self):
        bad = [
            "text",
            [1],
            [{"code": "", "name": "n", "weight": 100}],
            [{"code": "a", "name": "", "weight": 100}],
            [{"code": "a", "name": "n", "weight": 0}],
            [{"code": "a", "name": "n", "weight": -5}],
            [{"code": "a", "name": "n", "weight": "100"}],
            [{"code": "a", "name": "n", "weight": True}],
            [{"code": "a", "name": "n", "weight": 100, "target": 0}],
            [
                {"code": "a", "name": "n", "weight": 50},
                {"code": "a", "name": "m", "weight": 50},
            ],
        ]
        for domains in bad:
            with self.assertRaises(ValidationError, msg=str(domains)):
                self.make(domains)

    def test_full_clean_also_rejects(self):
        bp = CertificationBlueprint(
            vendor="V", exam_code="Z", title="T", domains=_domains(10, 10)
        )
        with self.assertRaises(ValidationError):
            bp.full_clean()


class MappingRulesTests(BlueprintTestBase):
    def test_duplicate_mapping_refused(self):
        bp = self.make(_domains(100))
        self.map(bp, "D1", 5)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.map(bp, "D1", 5)

    def test_same_item_other_domain_or_type_allowed(self):
        bp = self.make(_domains(50, 50))
        self.map(bp, "D1", 5)
        self.map(bp, "D2", 5)
        self.map(bp, "D1", 5, model="lesson")
        self.assertEqual(bp.mappings.count(), 3)

    def test_unknown_domain_refused(self):
        bp = self.make(_domains(100))
        with self.assertRaises(ValidationError):
            self.map(bp, "NOPE", 1)

    def test_unmappable_type_refused(self):
        bp = self.make(_domains(100))
        with self.assertRaises(ValidationError):
            BlueprintMapping.objects.create(
                blueprint=bp,
                domain_code="D1",
                content_type=ContentType.objects.get_for_model(CertificationBlueprint),
                object_id=1,
            )


class CoverageTests(BlueprintTestBase):
    def test_zero_percent(self):
        bp = self.make(_domains(60, 40))
        cov = blueprint_coverage(bp)
        self.assertEqual(cov["overall_percent"], 0.0)
        self.assertEqual([d["percent"] for d in cov["domains"]], [0.0, 0.0])
        self.assertEqual(len(cov["gaps"]), 2)

    def test_partial(self):
        bp = self.make(_domains(60, 40))
        self.map(bp, "D1", 1)
        cov = blueprint_coverage(bp)
        self.assertEqual([d["percent"] for d in cov["domains"]], [100.0, 0.0])
        self.assertEqual(cov["overall_percent"], 60.0)
        self.assertEqual([g["code"] for g in cov["gaps"]], ["D2"])

    def test_partial_within_a_domain_uses_target(self):
        bp = self.make(_domains(100, target=4))
        self.map(bp, "D1", 1)
        self.assertEqual(blueprint_coverage(bp)["domains"][0]["percent"], 25.0)
        self.map(bp, "D1", 2, model="lesson")
        self.assertEqual(blueprint_coverage(bp)["overall_percent"], 50.0)

    def test_full(self):
        bp = self.make(_domains(60, 40))
        self.map(bp, "D1", 1)
        self.map(bp, "D2", 1)
        cov = blueprint_coverage(bp)
        self.assertEqual(cov["overall_percent"], 100.0)
        self.assertEqual(cov["gaps"], [])

    def test_over_target_capped_at_100(self):
        bp = self.make(_domains(100))
        for i in range(3):
            self.map(bp, "D1", i)
        cov = blueprint_coverage(bp)
        self.assertEqual(cov["domains"][0]["percent"], 100.0)
        self.assertEqual(cov["overall_percent"], 100.0)

    def test_empty_blueprint(self):
        bp = self.make([])
        cov = blueprint_coverage(bp)
        self.assertEqual(cov, {"overall_percent": 0.0, "domains": [], "gaps": []})
        self.assertEqual(blueprint_gaps(bp), [])

    def test_gaps_in_domain_order(self):
        bp = self.make(_domains(25, 25, 25, 25))
        self.map(bp, "D3", 1)
        self.assertEqual([g["code"] for g in blueprint_gaps(bp)], ["D1", "D2", "D4"])

    def test_other_blueprint_mappings_ignored(self):
        a = self.make(_domains(100), code="A")
        b = self.make(_domains(100), code="B")
        self.map(a, "D1", 1)
        self.assertEqual(blueprint_coverage(b)["overall_percent"], 0.0)


class FixtureTests(TestCase):
    def test_aws_fixture_loads_and_sums_100(self):
        call_command("loaddata", "blueprint_aws_clf_c02", verbosity=0)
        bp = CertificationBlueprint.objects.get(exam_code="CLF-C02")
        self.assertEqual(sum(d["weight"] for d in bp.domains), 100)
        self.assertTrue(bp.source_url.startswith("https://"))
        self.assertEqual(blueprint_coverage(bp)["overall_percent"], 0.0)


class AdminReadOnlyTests(BlueprintTestBase):
    def test_admin_is_read_only(self):
        from django.contrib import admin

        for model in (CertificationBlueprint, BlueprintMapping):
            ma = admin.site._registry[model]
            self.assertFalse(ma.has_add_permission(None))
            self.assertFalse(ma.has_change_permission(None))
            self.assertFalse(ma.has_delete_permission(None))
