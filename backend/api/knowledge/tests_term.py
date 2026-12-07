"""P17 T9: knowledge.Term and the termbase glossary in scene parity."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from api.courses.models import Domain
from api.knowledge.models import Term
from services import scene_parity as sp
from services.tests.test_card_grammar import good_spec


def domain(slug):
    return Domain.objects.create(name=slug, slug=slug, icon="x")


def failed(results, check):
    return [r for r in results if r["status"] == "fail" and r["check"] == check]


class TermModelTests(TestCase):
    def test_create_and_defaults(self):
        t = Term.objects.create(en="cache", ar="الذاكرة المؤقتة")
        self.assertEqual(t.ar_variants, [])
        self.assertFalse(t.keep_english_in_parentheses)
        self.assertEqual(t.forms_ar(), ["الذاكرة المؤقتة"])

    def test_unique_en_per_domain(self):
        d1, d2 = domain("a"), domain("b")
        Term.objects.create(en="cache", ar="x", domain=d1)
        Term.objects.create(en="cache", ar="y", domain=d2)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Term.objects.create(en="cache", ar="z", domain=d1)

    def test_unique_en_among_global_terms(self):
        Term.objects.create(en="cache", ar="x")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Term.objects.create(en="cache", ar="y")

    def test_variants_must_be_a_short_list_of_text(self):
        ok = Term(en="a", ar="b", ar_variants=["c", "d"])
        ok.full_clean()
        for bad in ("c", [1], [""], ["x"] * 21, {"a": 1}):
            with self.assertRaises(ValidationError, msg=repr(bad)):
                Term(en="a2", ar="b", ar_variants=bad).full_clean()
        self.assertEqual(ok.forms_ar(), ["b", "c", "d"])

    def test_deleting_the_domain_deletes_its_terms(self):
        d = domain("gone")
        Term.objects.create(en="cache", ar="x", domain=d)
        d.delete()
        self.assertFalse(Term.objects.exists())


class TermbaseParityTests(TestCase):
    def test_empty_termbase_is_not_run_never_pass(self):
        res = sp.check_parity_with_termbase(good_spec())
        self.assertEqual([r["status"] for r in res if r["check"] == "glossary"], ["not_run"])

    def test_term_in_use_passes_and_fails(self):
        Term.objects.create(en="cache", ar="الذاكرة المؤقتة", ar_variants=["الكاش"])
        res = sp.check_parity_with_termbase(good_spec())
        self.assertEqual(failed(res, "glossary"), [])
        self.assertTrue([r for r in res if r["check"] == "glossary" and r["status"] == "pass"])
        spec = good_spec()
        spec["beats"][1]["text"]["ar"] = "اسأل المخزن أولا."
        self.assertEqual(len(failed(sp.check_parity_with_termbase(spec), "glossary")), 1)
        spec["beats"][1]["text"]["ar"] = "اسأل الكاش أولا."  # an accepted variant
        self.assertEqual(failed(sp.check_parity_with_termbase(spec), "glossary"), [])

    def test_keep_english_in_parentheses(self):
        Term.objects.create(en="cache", ar="الذاكرة المؤقتة", keep_english_in_parentheses=True)
        # "cache" is used in beats 1 and 3 of the fixture, so two beats fail without the parentheses
        self.assertEqual(len(failed(sp.check_parity_with_termbase(good_spec()), "glossary")), 2)
        spec = good_spec()
        spec["beats"][1]["text"]["ar"] = "اسأل الذاكرة المؤقتة (cache) أولا."
        spec["beats"][3]["text"]["ar"] = "الذاكرة المؤقتة (cache) توفر العمل المتكرر."
        self.assertEqual(failed(sp.check_parity_with_termbase(spec), "glossary"), [])

    def test_domain_term_replaces_the_global_one_and_other_domains_are_ignored(self):
        d, other = domain("d"), domain("o")
        Term.objects.create(en="cache", ar="المخزن")  # global form is not in the spec
        Term.objects.create(en="cache", ar="الذاكرة المؤقتة", domain=d)
        Term.objects.create(en="server", ar="غير موجود", domain=other)
        self.assertEqual(failed(sp.check_parity_with_termbase(good_spec(), domain=d), "glossary"), [])
        self.assertEqual(len(failed(sp.check_parity_with_termbase(good_spec()), "glossary")), 2)  # global only
        self.assertEqual(
            [g["ar"] for g in sp.termbase_glossary(d)], ["الذاكرة المؤقتة"]
        )
