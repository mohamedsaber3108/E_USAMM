"""P27-01 plumbing tests: flags fail closed, learner-data registry, permission codes, self_reported verb."""

from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from api.core.feature_registry import REGISTRY as FEATURES
from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission
from api.practice.flags import practice_v2_flag
from services import learner_data_registry, learning_events
from services.p27_flags import (
    P27_FLAGS,
    bkt_gating_effective,
    flag_on,
    hint_weights_mode,
    review_queue_allowed,
)

BACKEND = Path(__file__).resolve().parents[2]
NOT_TRUE = (False, None, "", "true", "True", "1", 1, 1.0, "yes", [], {}, "on")


class _Course:
    def __init__(self, slug):
        self.slug = slug


class FlagDefaultTests(SimpleTestCase):
    def test_every_flag_is_a_real_bool_and_off_by_default(self):
        for name in P27_FLAGS:
            self.assertTrue(hasattr(settings, name), name)
            self.assertIn(getattr(settings, name), (True, False), name)
        # The test environment sets none of them; if a developer exports one, skip rather than fail.
        for name in P27_FLAGS:
            if getattr(settings, name) is True:
                self.skipTest(f"{name} is on in this environment")

    def test_env_parser_accepts_only_explicit_on_values(self):
        for raw in (None, "", "0", "false", "ture", "TRUE;", " ", 1, True):
            self.assertIs(practice_v2_flag(raw), False, raw)
        for raw in ("1", "true", "YES", " on "):
            self.assertIs(practice_v2_flag(raw), True, raw)

    def test_flag_on_fails_closed_for_anything_but_true(self):
        for name in P27_FLAGS:
            for value in NOT_TRUE:
                with override_settings(**{name: value}):
                    self.assertIs(flag_on(name), False, f"{name}={value!r}")
            with override_settings(**{name: True}):
                self.assertIs(flag_on(name), True, name)

    def test_unknown_flag_name_is_off(self):
        self.assertIs(flag_on("DEBUG"), False)
        self.assertIs(flag_on("NOT_A_FLAG"), False)

    def test_hint_weights_mode_only_known_values(self):
        for value in ("off", "shadow", "live"):
            with override_settings(HINT_WEIGHTS_MODE=value):
                self.assertEqual(hint_weights_mode(), value)
        for value in ("LIVE", "Shadow", "on", "", None, True, 1, ["live"]):
            with override_settings(HINT_WEIGHTS_MODE=value):
                self.assertEqual(hint_weights_mode(), "off", repr(value))
        with override_settings():
            del settings.HINT_WEIGHTS_MODE
            self.assertEqual(hint_weights_mode(), "off")

    def test_settings_value_of_hint_mode_is_normalised(self):
        self.assertIn(settings.HINT_WEIGHTS_MODE, ("off", "shadow", "live"))

    def test_bkt_gating_needs_shadow_too(self):
        for shadow, gating, expected in ((False, False, False), (True, False, False), (False, True, False), (True, True, True)):
            with override_settings(BKT_SHADOW_ENABLED=shadow, BKT_GATING_ENABLED=gating):
                self.assertIs(bkt_gating_effective(), expected, (shadow, gating))
        with override_settings(BKT_SHADOW_ENABLED="true", BKT_GATING_ENABLED=True):
            self.assertIs(bkt_gating_effective(), False)

    def test_limits_are_positive_ints_and_allowlists_default_empty(self):
        for name in (
            "H5P_MAX_ZIP_MB", "H5P_MAX_FILES", "XAPI_MAX_BYTES", "XAPI_RATE_PER_MIN", "INK_MAX_STORY_KB",
            "INK_MAX_STEPS", "BKT_FIT_MAX_CONCEPTS", "BKT_FIT_MAX_OBS", "REVIEW_ITEMS_PER_DAY",
        ):
            value = getattr(settings, name)
            self.assertIs(type(value), int, name)
            self.assertGreater(value, 0, name)
        self.assertIsInstance(settings.H5P_LIBRARY_ALLOWLIST, list)
        self.assertIsInstance(settings.REVIEW_QUEUE_COURSES, list)
        self.assertEqual(settings.H5P_SERVE_MODE, "django")


class ReviewQueueAllowedTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="p27a@example.com", password="pw-12345-x")

    def test_flag_off_denies_everyone(self):
        with override_settings(REVIEW_QUEUE_ENABLED=False, REVIEW_QUEUE_COURSES=["*", "a"]):
            self.assertFalse(review_queue_allowed(self.user, _Course("a")))

    def test_flag_on_with_empty_list_is_nobody(self):
        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=[]):
            self.assertFalse(review_queue_allowed(self.user, _Course("a")))

    def test_only_listed_course_is_allowed(self):
        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=["a"]):
            self.assertTrue(review_queue_allowed(self.user, _Course("a")))
            self.assertTrue(review_queue_allowed(self.user, "a"))
            self.assertFalse(review_queue_allowed(self.user, _Course("b")))

    def test_star_means_all_courses(self):
        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=["*"]):
            self.assertTrue(review_queue_allowed(self.user, _Course("anything")))
        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES="*"):
            self.assertTrue(review_queue_allowed(self.user, _Course("anything")))

    def test_bad_inputs_are_denied(self):
        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=["a"]):
            self.assertFalse(review_queue_allowed(None, _Course("a")))
            self.assertFalse(review_queue_allowed(self.user, None))
            self.assertFalse(review_queue_allowed(self.user, _Course("")))
            self.assertFalse(review_queue_allowed(self.user, 5))
        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=None):
            self.assertFalse(review_queue_allowed(self.user, _Course("a")))
        with override_settings(REVIEW_QUEUE_ENABLED="true", REVIEW_QUEUE_COURSES=["a"]):
            self.assertFalse(review_queue_allowed(self.user, _Course("a")))

    def test_anonymous_user_is_denied(self):
        from django.contrib.auth.models import AnonymousUser

        with override_settings(REVIEW_QUEUE_ENABLED=True, REVIEW_QUEUE_COURSES=["*"]):
            self.assertFalse(review_queue_allowed(AnonymousUser(), _Course("a")))


class PermissionCodeTests(TestCase):
    def test_codes_are_in_catalogue_role_only_and_not_low(self):
        for code in ("lia_import.manage", "experiments.manage"):
            perm = CATALOGUE[code]
            self.assertTrue(perm.role_only, code)
            self.assertEqual(perm.django_perm, "", code)
            self.assertIn(perm.sensitivity, ("high", "critical"), code)

    def test_staff_without_role_is_denied_and_superuser_allowed(self):
        User = get_user_model()
        staff = User.objects.create_user(email="p27s@example.com", password="pw-12345-x", is_staff=True)
        root = User.objects.create_superuser(email="p27r@example.com", password="pw-12345-x")
        for code in ("lia_import.manage", "experiments.manage"):
            self.assertFalse(has_catalogue_permission(staff, code), code)
            self.assertTrue(has_catalogue_permission(root, code), code)


class SelfReportedVerbTests(TestCase):
    ALLOWED_FILES = {"services/learning_events.py", "services/doer_kpi.py", "services/learner_data_registry.py"}

    def test_verb_and_keys_registered(self):
        self.assertIn("self_reported", learning_events.VERBS)
        for key in ("source", "h5p_package_id", "verb_id", "score_scaled"):
            self.assertIn(key, learning_events.ALLOWED_KEYS)

    def test_payload_with_new_keys_validates(self):
        clean = learning_events.validate_payload(
            {"source": "h5p", "h5p_package_id": "12", "verb_id": "answered", "score_scaled": 1.0}
        )
        self.assertEqual(clean["source"], "h5p")

    def test_free_text_still_refused_in_new_keys(self):
        with self.assertRaises(learning_events.InvalidEventData):
            learning_events.validate_payload({"source": "free text with spaces"})

    def test_existing_verbs_unchanged(self):
        for verb in ("attempted", "answered", "completed", "mastered", "reviewed", "hinted", "asked_ai", "started_sim", "decided"):
            self.assertIn(verb, learning_events.VERBS)

    def test_no_reader_names_self_reported(self):
        """Mastery, BKT, FSRS, XP, certificate and gating code must not select events by this verb.

        Only the verb list, the doer KPI, the learner-data registry note and the H5P writer may name it.
        """
        offenders = []
        for path in BACKEND.rglob("*.py"):
            rel = path.relative_to(BACKEND).as_posix()
            name = path.name
            if name.startswith(("test", "tests")) or "/tests/" in rel or "/migrations/" in rel:
                continue
            if rel in self.ALLOWED_FILES or "h5p" in rel:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            # Only files that touch learning events matter; an unrelated string with the same word is fine.
            if "self_reported" in text and ("LearningEvent" in text or "learning_events" in text):
                offenders.append(rel)
        self.assertEqual(offenders, [])


class LearnerDataRegistryTests(TestCase):
    def test_learning_event_table_is_registered_with_cascade(self):
        models = {model._meta.label: (model, field) for model, field in learner_data_registry.installed_entries()}
        self.assertIn("analytics.LearningEvent", models)
        model, field = models["analytics.LearningEvent"]
        self.assertEqual(model._meta.get_field(field).remote_field.on_delete.__name__, "CASCADE")

    def test_unknown_label_is_skipped(self):
        with self.settings():
            original = list(learner_data_registry.LEARNER_DATA)
            learner_data_registry.LEARNER_DATA.append(("nope.Missing", "user"))
            try:
                labels = [m._meta.label for m, _f in learner_data_registry.installed_entries()]
            finally:
                learner_data_registry.LEARNER_DATA[:] = original
        self.assertNotIn("nope.Missing", labels)

    def test_collect_returns_only_this_users_rows_and_delete_removes_them(self):
        from api.analytics.models import LearningEvent

        User = get_user_model()
        me = User.objects.create_user(email="p27m@example.com", password="pw-12345-x")
        other = User.objects.create_user(email="p27o@example.com", password="pw-12345-x")
        for actor in (me, other):
            LearningEvent.objects.create(actor=actor, verb="attempted", object_type="card", object_id="1")
        rows = learner_data_registry.collect_learner_rows(me)
        self.assertEqual(rows["analytics.LearningEvent"].count(), 1)
        me.delete()
        self.assertFalse(LearningEvent.objects.filter(actor_id=me.pk).exists())
        self.assertEqual(LearningEvent.objects.filter(actor=other).count(), 1)

    def test_collect_without_user_is_empty(self):
        self.assertEqual(learner_data_registry.collect_learner_rows(None), {})


class FeatureRegistryRowsTests(SimpleTestCase):
    def test_every_p27_flag_has_a_feature_row_that_does_not_warn(self):
        by_flag = {f.flag: f for f in FEATURES if f.flag in P27_FLAGS}
        self.assertEqual(set(by_flag), set(P27_FLAGS))
        for flag, feature in by_flag.items():
            # Not optional: an optional row with no URL gives WARN, and --strict exits 1 on WARN.
            self.assertFalse(feature.optional, flag)
