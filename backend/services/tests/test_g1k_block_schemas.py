import copy

from django.test import SimpleTestCase

from services import card_elements as ce
from services import scene_spec as ss
from services.card_block_templates import BLOCK_TEMPLATES, G1K_BLOCKS
from services.tests.test_element_blocks import spec_with


def bad(block, mutate):
    data = copy.deepcopy(BLOCK_TEMPLATES[block]["example"])
    mutate(data)
    return ce.validate_element(block, data)


class G1kTemplateTests(SimpleTestCase):
    def test_five_blocks_each_have_a_template_and_are_registered(self):
        self.assertEqual(G1K_BLOCKS, ("self_explanation", "confidence_slider", "source_note", "expert_tip", "common_mistake"))
        for block in G1K_BLOCKS:
            self.assertIn(block, BLOCK_TEMPLATES)
            self.assertIn(block, ss.DATA_BLOCKS)
            self.assertTrue(BLOCK_TEMPLATES[block]["use_when"] and BLOCK_TEMPLATES[block]["rules"])

    def test_every_template_example_is_valid_alone_and_inside_a_scene(self):
        for block in G1K_BLOCKS:
            example = BLOCK_TEMPLATES[block]["example"]
            with self.subTest(block=block):
                self.assertEqual(ce.validate_element(block, example), [])
                data = {k: v for k, v in example.items() if k not in ("alt", "fallback")}
                self.assertEqual(ss.validate_scene_spec(spec_with(block, data)), [])

    def test_self_explanation_template_says_no_ai_grading(self):
        self.assertIn("No AI", BLOCK_TEMPLATES["self_explanation"]["use_when"])

    def test_example_texts_have_no_markup_and_fit_the_limit(self):
        for block in G1K_BLOCKS:
            for key in ("prompt", "text"):
                value = BLOCK_TEMPLATES[block]["example"].get(key)
                if value:
                    for lang in ("en", "ar"):
                        self.assertNotIn("<", value[lang])
                        self.assertLessEqual(len(value[lang]), ce.MAX_PAIR_LEN)


class G1kInvalidTests(SimpleTestCase):
    def test_missing_alt_or_fallback_fails_for_every_block(self):
        for block in G1K_BLOCKS:
            for key in ("alt", "fallback"):
                with self.subTest(block=block, key=key):
                    self.assertTrue(bad(block, lambda d: d.pop(key)))

    def test_empty_ar_alt_fails_for_every_block(self):
        for block in G1K_BLOCKS:
            with self.subTest(block=block):
                self.assertTrue(bad(block, lambda d: d["alt"].update(ar="")))

    def test_unknown_key_fails_for_every_block(self):
        for block in G1K_BLOCKS:
            with self.subTest(block=block):
                self.assertTrue(any("unknown key" in e for e in bad(block, lambda d: d.update(extra=1))))

    def test_pair_blocks_reject_missing_language_markup_and_long_text(self):
        for block, key in (("self_explanation", "prompt"), ("confidence_slider", "prompt"),
                           ("expert_tip", "text"), ("common_mistake", "text")):
            with self.subTest(block=block):
                self.assertTrue(bad(block, lambda d: d[key].update(ar="")))
                self.assertTrue(bad(block, lambda d: d[key].update(en="<b>x</b>")))
                self.assertTrue(bad(block, lambda d: d[key].update(en="x" * (ce.MAX_PAIR_LEN + 1))))
                self.assertTrue(bad(block, lambda d: d.update({key: "plain string"})))

    def test_source_note(self):
        self.assertTrue(bad("source_note", lambda d: d.update(source="<b>WHO</b>")))
        self.assertTrue(bad("source_note", lambda d: d.update(source="x" * (ce.MAX_STR_LEN + 1))))
        self.assertTrue(bad("source_note", lambda d: d.update(source="  ")))
        self.assertTrue(bad("source_note", lambda d: d.update(source={"en": "WHO", "ar": "WHO"})))
