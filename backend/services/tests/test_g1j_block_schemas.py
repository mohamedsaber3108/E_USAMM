import copy

from django.test import SimpleTestCase

from services import card_elements as ce
from services import scene_spec as ss
from services.card_block_templates import BLOCK_TEMPLATES, G1J_BLOCKS
from services.tests.test_element_blocks import spec_with


def bad(block, mutate):
    data = copy.deepcopy(BLOCK_TEMPLATES[block]["example"])
    mutate(data)
    return ce.validate_element(block, data)


class G1jTemplateTests(SimpleTestCase):
    def test_three_blocks_each_have_a_template_and_are_registered(self):
        self.assertEqual(G1J_BLOCKS, ("document_annotate", "conversation_sim", "persona_card"))
        for block in G1J_BLOCKS:
            self.assertIn(block, BLOCK_TEMPLATES)
            self.assertIn(block, ss.DATA_BLOCKS)
            self.assertTrue(BLOCK_TEMPLATES[block]["use_when"] and BLOCK_TEMPLATES[block]["rules"])

    def test_every_template_example_is_valid_alone_and_inside_a_scene(self):
        for block in G1J_BLOCKS:
            example = BLOCK_TEMPLATES[block]["example"]
            with self.subTest(block=block):
                self.assertEqual(ce.validate_element(block, example), [])
                data = {k: v for k, v in example.items() if k not in ("alt", "fallback")}
                self.assertEqual(ss.validate_scene_spec(spec_with(block, data)), [])

    def test_conversation_sim_template_says_no_ai_at_runtime(self):
        self.assertIn("no AI", BLOCK_TEMPLATES["conversation_sim"]["use_when"])


class G1jInvalidTests(SimpleTestCase):
    def test_missing_alt_or_fallback_fails_for_every_block(self):
        for block in G1J_BLOCKS:
            for key in ("alt", "fallback"):
                with self.subTest(block=block, key=key):
                    self.assertTrue(bad(block, lambda d: d.pop(key)))

    def test_unknown_key_fails_for_every_block(self):
        for block in G1J_BLOCKS:
            with self.subTest(block=block):
                self.assertTrue(any("unknown key" in e for e in bad(block, lambda d: d.update(extra=1))))

    def test_document_annotate(self):
        self.assertTrue(bad("document_annotate", lambda d: d["notes"][0]["mark"].update(en="not in the text")))
        self.assertTrue(bad("document_annotate", lambda d: d["notes"][0]["mark"].update(ar="ليست في النص")))
        self.assertTrue(bad("document_annotate", lambda d: d.update(notes=[])))
        self.assertTrue(bad("document_annotate", lambda d: d.update(document="plain string")))
        self.assertTrue(bad("document_annotate", lambda d: d["notes"][0]["text"].update(en="<b>x</b>")))

    def test_conversation_sim(self):
        self.assertTrue(bad("conversation_sim", lambda d: d["turns"][0].update(who="bot")))
        self.assertTrue(bad("conversation_sim", lambda d: d.update(turns=[])))
        self.assertTrue(bad("conversation_sim", lambda d: d["turns"][0].update(text={"en": "hi", "ar": ""})))
        self.assertTrue(bad("conversation_sim", lambda d: d["turns"][0].pop("who")))

    def test_persona_card(self):
        self.assertTrue(bad("persona_card", lambda d: d.update(goals=[])))
        self.assertTrue(bad("persona_card", lambda d: d.update(pains=[])))
        self.assertTrue(bad("persona_card", lambda d: d.update(persona="Salma")))
        self.assertTrue(bad("persona_card", lambda d: d["goals"][0].update(en="<i>x</i>")))
