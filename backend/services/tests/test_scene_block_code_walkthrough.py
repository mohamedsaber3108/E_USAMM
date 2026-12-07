from django.test import SimpleTestCase

from services import scene_spec as ss
from services.tests.test_scene_spec import make_spec


class CodeWalkthroughBlockTests(SimpleTestCase):
    def test_block_name_is_known_and_spec_valid(self):
        self.assertIn("code_walkthrough", ss.BLOCKS)
        spec = make_spec()
        for beat in spec["beats"]:
            beat["block"] = "code_walkthrough"
        for el in spec["elements"]:
            el["kind"] = "text"
        self.assertEqual(ss.validate_scene_spec(spec), [])

    def test_learner_view_keeps_the_block(self):
        spec = make_spec()
        spec["beats"][0]["block"] = "code_walkthrough"
        self.assertEqual(ss.learner_view(spec)["beats"][0]["block"], "code_walkthrough")
