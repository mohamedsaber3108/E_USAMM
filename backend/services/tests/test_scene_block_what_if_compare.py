from django.test import SimpleTestCase

from services import scene_spec as ss
from services.tests.test_scene_spec import make_spec


class WhatIfCompareBlockTests(SimpleTestCase):
    def test_names_are_known_and_specs_are_valid(self):
        for name in ("what_if_slider", "compare_split"):
            with self.subTest(block=name):
                self.assertIn(name, ss.BLOCKS)
                self.assertNotIn(name, ss.DATA_BLOCKS)
                spec = make_spec()
                for beat in spec["beats"]:
                    beat["block"] = name
                self.assertEqual(ss.validate_scene_spec(spec), [])
                self.assertEqual(ss.learner_view(spec)["beats"][0]["block"], name)
