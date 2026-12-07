from django.test import SimpleTestCase

from services import scene_spec as ss
from services.tests.test_scene_spec import make_spec


class MathPlotBlockTests(SimpleTestCase):
    def test_block_name_is_known_and_spec_with_connect_is_valid(self):
        self.assertIn("math_plot", ss.BLOCKS)
        spec = make_spec()
        for beat in spec["beats"]:
            beat["block"] = "math_plot"
        spec["beats"][1]["ops"] = [{"op": "connect", "target": "e0", "to": "e1"}]
        self.assertEqual(ss.validate_scene_spec(spec), [])

    def test_learner_view_keeps_the_block(self):
        spec = make_spec()
        spec["beats"][0]["block"] = "math_plot"
        self.assertEqual(ss.learner_view(spec)["beats"][0]["block"], "math_plot")
