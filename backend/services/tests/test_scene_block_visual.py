from django.test import SimpleTestCase

from services import scene_spec as ss
from services.tests.test_scene_spec import make_spec

NAMES = ("timeline", "hotspot_image", "analogy_bridge", "character_moment", "sketchnote_summary")


class VisualBlockTests(SimpleTestCase):
    def test_names_are_known_and_specs_are_valid(self):
        for name in NAMES:
            with self.subTest(block=name):
                self.assertIn(name, ss.BLOCKS)
                self.assertNotIn(name, ss.DATA_BLOCKS)
                spec = make_spec()
                for beat in spec["beats"]:
                    beat["block"] = name
                self.assertEqual(ss.validate_scene_spec(spec), [])
                self.assertEqual(ss.learner_view(spec)["beats"][0]["block"], name)

    def test_plain_block_takes_no_data(self):
        spec = make_spec()
        spec["beats"][0]["block"] = "timeline"
        spec["beats"][0]["data"] = {}
        self.assertTrue(ss.validate_scene_spec(spec))
