import copy

from django.test import SimpleTestCase

from services import card_elements as ce
from services import scene_spec as ss
from services.card_block_templates import BLOCK_TEMPLATES, G1A_BLOCKS
from services.tests.test_element_blocks import spec_with


def bad(block, mutate):
    data = copy.deepcopy(BLOCK_TEMPLATES[block]["example"])
    mutate(data)
    return ce.validate_element(block, data)


class G1aTemplateTests(SimpleTestCase):
    def test_six_blocks_each_have_a_template_and_are_registered(self):
        self.assertTrue(set(G1A_BLOCKS) <= set(BLOCK_TEMPLATES))
        self.assertEqual(len(G1A_BLOCKS), 6)
        for block in G1A_BLOCKS:
            self.assertIn(block, ss.DATA_BLOCKS)
            self.assertTrue(BLOCK_TEMPLATES[block]["use_when"] and BLOCK_TEMPLATES[block]["rules"])

    def test_every_template_example_is_valid_alone_and_inside_a_scene(self):
        for block in G1A_BLOCKS:
            example = BLOCK_TEMPLATES[block]["example"]
            with self.subTest(block=block):
                self.assertEqual(ce.validate_element(block, example), [])
                data = {k: v for k, v in example.items() if k not in ("alt", "fallback")}
                self.assertEqual(ss.validate_scene_spec(spec_with(block, data)), [])


class G1aInvalidTests(SimpleTestCase):
    def test_missing_alt_or_fallback_fails_for_every_block(self):
        for block in G1A_BLOCKS:
            for key in ("alt", "fallback"):
                with self.subTest(block=block, key=key):
                    self.assertTrue(bad(block, lambda d: d.pop(key)))

    def test_unknown_key_fails_for_every_block(self):
        for block in G1A_BLOCKS:
            with self.subTest(block=block):
                self.assertTrue(any("unknown key" in e for e in bad(block, lambda d: d.update(extra=1))))

    def test_metric_panel(self):
        self.assertTrue(bad("metric_panel", lambda d: d["metrics"][0].update(values=[])))
        self.assertTrue(bad("metric_panel", lambda d: d["metrics"][0].update(values=["<b>1</b>"])))
        self.assertTrue(bad("metric_panel", lambda d: d["metrics"][0].update(label={"en": "x", "ar": ""})))

    def test_toggle_compare(self):
        self.assertTrue(bad("toggle_compare", lambda d: d["variants"].pop()))
        self.assertTrue(bad("toggle_compare", lambda d: d.update(variants=d["variants"] * 3)))
        self.assertTrue(bad("toggle_compare", lambda d: d["variants"][0].update(text="plain string")))

    def test_scale_stepper(self):
        self.assertTrue(bad("scale_stepper", lambda d: d["levels"].pop()))
        self.assertTrue(bad("scale_stepper", lambda d: d.update(levels=d["levels"] * 4)))
        self.assertTrue(bad("scale_stepper", lambda d: d["levels"][0].update(text={"en": "<i>x</i>", "ar": "س"})))

    def test_tradeoff_matrix(self):
        self.assertTrue(bad("tradeoff_matrix", lambda d: d["options"][0]["scores"].append(1)))
        self.assertTrue(bad("tradeoff_matrix", lambda d: d["options"][0].update(scores=[9, 1])))
        self.assertTrue(bad("tradeoff_matrix", lambda d: d["criteria"][0].update(weight=6)))
        self.assertTrue(bad("tradeoff_matrix", lambda d: d["criteria"].pop()))

    def test_layered_zoom(self):
        self.assertTrue(bad("layered_zoom", lambda d: d.update(levels=[])))
        self.assertTrue(bad("layered_zoom", lambda d: d["levels"][0].pop("title")))

    def test_timeline_scrub(self):
        self.assertTrue(bad("timeline_scrub", lambda d: d["events"][0].update(when="x" * 33)))
        self.assertTrue(bad("timeline_scrub", lambda d: d["events"][0].update(when="<b>1990</b>")))
        self.assertTrue(bad("timeline_scrub", lambda d: d.update(events="not a list")))
