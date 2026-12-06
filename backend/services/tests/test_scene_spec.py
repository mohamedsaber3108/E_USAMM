import copy
import json

from django.test import SimpleTestCase

from services import scene_spec as ss


def make_spec(n_beats=3, n_elements=2):
    elements = [
        {"id": f"e{i}", "kind": "box", "x": i % 12, "y": i // 12, "style": "primary",
         "label": {"en": f"Box {i}", "ar": f"صندوق {i}"}}
        for i in range(n_elements)
    ]
    beats = [
        {"id": f"b{i}", "block": "explainer_canvas",
         "text": {"en": f"Step {i}", "ar": f"خطوة {i}"},
         "ops": [{"op": "highlight", "target": "e0"}], "reveal": "auto"}
        for i in range(n_beats)
    ]
    return {"elements": elements, "beats": beats}


def with_check(spec):
    spec = copy.deepcopy(spec)
    spec["beats"][1]["reveal"] = "after_check"
    spec["beats"][1]["check"] = {"type": "predict", "prompt": {"en": "What next?", "ar": "ماذا بعد؟"}}
    spec["beats"][1]["server"] = {"check_key": "cache_hit"}
    return spec


class ValidSpecTests(SimpleTestCase):
    def test_valid_spec(self):
        self.assertEqual(ss.validate_scene_spec(make_spec()), [])

    def test_valid_spec_with_check(self):
        self.assertEqual(ss.validate_scene_spec(with_check(make_spec())), [])

    def test_non_dict(self):
        for bad in (None, [], "x", 3):
            self.assertEqual(ss.validate_scene_spec(bad), ["spec: must be an object"])


class LimitTests(SimpleTestCase):
    def test_beats_edges(self):
        for n, ok in ((2, False), (3, True), (9, True), (10, False)):
            errs = ss.validate_scene_spec(make_spec(n_beats=n))
            self.assertEqual(errs == [], ok, (n, errs))

    def test_elements_edges(self):
        for n, ok in ((24, True), (25, False)):
            errs = ss.validate_scene_spec(make_spec(n_elements=n))
            self.assertEqual(errs == [], ok, (n, errs))

    def test_ops_edges(self):
        for n, ok in ((8, True), (9, False)):
            spec = make_spec()
            spec["beats"][0]["ops"] = [{"op": "pulse", "target": "e0"}] * n
            self.assertEqual(ss.validate_scene_spec(spec) == [], ok, n)

    def test_grid_edges(self):
        for field, val, ok in (("x", 0, True), ("x", 11, True), ("x", 12, False), ("x", -1, False),
                               ("y", 0, True), ("y", 7, True), ("y", 8, False), ("y", -1, False)):
            spec = make_spec()
            spec["elements"][1]["x"], spec["elements"][1]["y"] = 5, 5
            spec["elements"][1][field] = val
            self.assertEqual(ss.validate_scene_spec(spec) == [], ok, (field, val))

    def test_grid_rejects_bool_and_float(self):
        for bad in (True, 1.0, "1", None):
            spec = make_spec()
            spec["elements"][1]["x"] = bad
            self.assertTrue(ss.validate_scene_spec(spec), bad)

    def test_text_length_edges(self):
        for n, ok in ((ss.MAX_TEXT_LEN, True), (ss.MAX_TEXT_LEN + 1, False)):
            spec = make_spec()
            spec["beats"][0]["text"]["en"] = "a" * n
            self.assertEqual(ss.validate_scene_spec(spec) == [], ok, n)

    def test_label_length_edges(self):
        for n, ok in ((ss.MAX_LABEL_LEN, True), (ss.MAX_LABEL_LEN + 1, False)):
            spec = make_spec()
            spec["elements"][0]["label"]["ar"] = "ب" * n
            self.assertEqual(ss.validate_scene_spec(spec) == [], ok, n)


class ParityTests(SimpleTestCase):
    def test_missing_ar_text(self):
        spec = make_spec()
        del spec["beats"][0]["text"]["ar"]
        self.assertIn("beats[0].text.ar: required, non-empty text", ss.validate_scene_spec(spec))

    def test_blank_ar_text(self):
        spec = make_spec()
        spec["beats"][0]["text"]["ar"] = "   "
        self.assertTrue(ss.validate_scene_spec(spec))

    def test_missing_en_label(self):
        spec = make_spec()
        spec["elements"][0]["label"]["en"] = ""
        self.assertIn("elements[0].label.en: required, non-empty text", ss.validate_scene_spec(spec))

    def test_missing_ar_check_prompt(self):
        spec = with_check(make_spec())
        del spec["beats"][1]["check"]["prompt"]["ar"]
        self.assertTrue(ss.validate_scene_spec(spec))


class ReferenceTests(SimpleTestCase):
    def test_unknown_kind(self):
        spec = make_spec()
        spec["elements"][0]["kind"] = "dragon"
        self.assertIn("elements[0].kind: unknown kind 'dragon'", ss.validate_scene_spec(spec))

    def test_unknown_style_block_op(self):
        spec = make_spec()
        spec["elements"][0]["style"] = "#ff0000"
        spec["beats"][0]["block"] = "react_code"
        spec["beats"][0]["ops"][0]["op"] = "eval"
        self.assertEqual(len(ss.validate_scene_spec(spec)), 3)

    def test_unknown_target(self):
        spec = make_spec()
        spec["beats"][0]["ops"][0]["target"] = "ghost"
        self.assertIn("beats[0].ops[0].target: unknown element 'ghost'", ss.validate_scene_spec(spec))

    def test_duplicate_element_id(self):
        spec = make_spec()
        spec["elements"][1]["id"] = "e0"
        self.assertIn("elements[1].id: duplicate id 'e0'", ss.validate_scene_spec(spec))

    def test_duplicate_beat_id(self):
        spec = make_spec()
        spec["beats"][2]["id"] = "b0"
        self.assertIn("beats[2].id: duplicate id 'b0'", ss.validate_scene_spec(spec))

    def test_bad_id_format(self):
        spec = make_spec()
        spec["elements"][0]["id"] = "Bad Id"
        spec["elements"][0]["id"] = "Bad Id"
        self.assertTrue(ss.validate_scene_spec(spec))

    def test_grid_overlap(self):
        spec = make_spec()
        spec["elements"][1]["x"], spec["elements"][1]["y"] = 0, 0
        self.assertTrue(any("overlaps" in e for e in ss.validate_scene_spec(spec)))

    def test_html_and_url_rejected(self):
        for bad in ("<script>x</script>", "see https://x.io", "javascript:alert(1)"):
            spec = make_spec()
            spec["beats"][0]["text"]["en"] = bad
            self.assertTrue(ss.validate_scene_spec(spec), bad)

    def test_unknown_key_rejected(self):
        spec = make_spec()
        spec["beats"][0]["onclick"] = "x"
        self.assertIn("beats[0]: unknown key 'onclick'", ss.validate_scene_spec(spec))

    def test_reveal_rules(self):
        spec = make_spec()
        spec["beats"][0]["reveal"] = "after_check"
        self.assertTrue(ss.validate_scene_spec(spec))
        spec["beats"][0]["reveal"] = "never"
        self.assertTrue(ss.validate_scene_spec(spec))

    def test_check_needs_server_key(self):
        spec = with_check(make_spec())
        del spec["beats"][1]["server"]
        self.assertTrue(any("check_key" in e for e in ss.validate_scene_spec(spec)))

    def test_server_block_without_check(self):
        spec = make_spec()
        spec["beats"][0]["server"] = {"check_key": "x"}
        self.assertTrue(ss.validate_scene_spec(spec))


class BannedNameTests(SimpleTestCase):
    def test_banned_key_names_rejected(self):
        for name in ("answer", "Explanation", "solution", "correctAnswer", "rubric", "outcome"):
            spec = make_spec()
            spec["beats"][0][name] = "x"
            errs = ss.validate_scene_spec(spec)
            self.assertTrue(any("reserved" in e for e in errs), name)

    def test_banned_name_inside_check(self):
        spec = with_check(make_spec())
        spec["beats"][1]["check"]["answer"] = "x"
        self.assertTrue(any("reserved" in e for e in ss.validate_scene_spec(spec)))


class HardeningTests(SimpleTestCase):
    BAD = ([1], {"a": 1})

    def _each(self, mutate, field):
        for bad in self.BAD:
            spec = with_check(make_spec())
            mutate(spec, bad)
            errs = ss.validate_scene_spec(spec)
            self.assertTrue(any(field in e for e in errs), (field, bad, errs))

    def test_unhashable_values_give_errors(self):
        self._each(lambda s, b: s["elements"][0].__setitem__("kind", b), "elements[0].kind")
        self._each(lambda s, b: s["elements"][0].__setitem__("style", b), "elements[0].style")
        self._each(lambda s, b: s["beats"][0].__setitem__("block", b), "beats[0].block")
        self._each(lambda s, b: s["beats"][0].__setitem__("reveal", b), "beats[0].reveal")
        self._each(lambda s, b: s["beats"][0]["ops"][0].__setitem__("op", b), "beats[0].ops[0].op")
        self._each(lambda s, b: s["beats"][0]["ops"][0].__setitem__("target", b), "beats[0].ops[0].target")
        self._each(lambda s, b: s["beats"][0]["ops"][0].__setitem__("to", b), "beats[0].ops[0].to")
        self._each(lambda s, b: s["beats"][1]["check"].__setitem__("type", b), "beats[1].check.type")

    def test_id_list_and_dict_give_errors(self):
        self._each(lambda s, b: s["elements"][0].__setitem__("id", b), "elements[0].id")
        self._each(lambda s, b: s["beats"][0].__setitem__("id", b), "beats[0].id")

    def test_node_cap_wide_shallow_spec(self):
        spec = make_spec()
        spec["elements"] = [{} for _ in range(ss.MAX_NODES + 1)]
        errs = ss.validate_scene_spec(spec)
        self.assertEqual(len(errs), 1)
        self.assertIn("more than", errs[0])

    def test_check_key_bool_refused(self):
        spec = with_check(make_spec())
        spec["beats"][1]["server"]["check_key"] = True
        errs = ss.validate_scene_spec(spec)
        self.assertTrue(any("beats[1].server.check_key" in e and "text or a number" in e for e in errs), errs)

    def test_deep_nesting_is_an_error_not_recursion(self):
        deep = cur = {}
        for _ in range(5000):
            cur["a"] = {}
            cur = cur["a"]
        spec = make_spec()
        spec["elements"][0]["label"] = deep
        errs = ss.validate_scene_spec(spec)
        self.assertEqual(len(errs), 1)
        self.assertIn("nesting", errs[0])

    def test_deep_list_nesting(self):
        deep = []
        for _ in range(5000):
            deep = [deep]
        spec = make_spec()
        spec["beats"][0]["ops"] = deep
        self.assertEqual(len(ss.validate_scene_spec(spec)), 1)

    def test_check_key_length_and_type(self):
        spec = with_check(make_spec())
        spec["beats"][1]["server"]["check_key"] = "k" * 65
        self.assertTrue(any("check_key" in e for e in ss.validate_scene_spec(spec)))
        spec["beats"][1]["server"]["check_key"] = ["x"]
        self.assertTrue(any("check_key" in e for e in ss.validate_scene_spec(spec)))
        spec["beats"][1]["server"]["check_key"] = "k" * 64
        self.assertEqual(ss.validate_scene_spec(spec), [])

    def test_error_count_is_capped(self):
        spec = make_spec(n_elements=24)
        for el in spec["elements"]:
            el["kind"] = "bad"
            el["style"] = "bad"
            el["x"] = 99
            el["y"] = 99
        errs = ss.validate_scene_spec(spec)
        self.assertEqual(len(errs), ss.MAX_ERRORS)
        self.assertIn("too many errors", errs[-1])


class LearnerViewTests(SimpleTestCase):
    def test_strips_check_answer(self):
        spec = with_check(make_spec())
        view = ss.learner_view(spec)
        self.assertNotIn("server", view["beats"][1])
        self.assertNotIn("cache_hit", json.dumps(view))
        self.assertIn("check", view["beats"][1])

    def test_does_not_mutate_input(self):
        spec = with_check(make_spec())
        before = copy.deepcopy(spec)
        ss.learner_view(spec)
        self.assertEqual(spec, before)

    def test_view_of_valid_spec_is_still_valid(self):
        spec = make_spec()
        self.assertEqual(ss.learner_view(spec), spec)

    def test_non_dict(self):
        self.assertEqual(ss.learner_view(None), {})
