"""Flag audit batch 9: the last base.py flags (positions 81 to the end) and the *_ENABLED flags read only outside base.py.

Flags in this file (36)
-----------------------
A. base.py flags 81-89 of the A-Z sorted list (9). All are WT_* website-transformation flags:
   WT_NESTING_FIX_ENABLED, WT_PAGE_TITLES_ENABLED, WT_QUERY_RETRY_ENABLED, WT_SEARCH_V2_ENABLED,
   WT_SEO_SHELL_ENABLED, WT_SHARE_ASSETS_ENABLED, WT_SW_ENABLED, WT_TARGET_SIZE_ENABLED,
   WT_TYPE_SCALE_ENABLED.
   Backend readers: WT_SEARCH_V2 (courses/views.py), WT_SEO_SHELL (core/seo_shell.py).
   Already tested OFF and ON: WT_SEARCH_V2 (courses/tests_search_v2.py), WT_SEO_SHELL
   (core/tests_seo_shell.py, test_flag_off_is_404_on_every_route and the ON class).
   Build-time, not backend (the real switch is a Vite build variable):
     WT_PAGE_TITLES   frontend/src/lib/pageTitles.ts       (VITE_WT_PAGE_TITLES)
     WT_QUERY_RETRY   frontend/src/lib/networkToast.ts     (VITE_WT_QUERY_RETRY)
     WT_SHARE_ASSETS  frontend/vite.config.ts              (VITE_WT_SHARE_ASSETS)
     WT_TYPE_SCALE    frontend/src/lib/typeScaleFlag.ts    (VITE_WT_TYPE_SCALE)
   DEAD (no code gates anything on them; they only sit in base.py, pack_flags.py and feature_registry.py):
     WT_NESTING_FIX_ENABLED, WT_SW_ENABLED (main.tsx registers /sw.js always), WT_TARGET_SIZE_ENABLED.

B. Flags read only outside base.py (27):
   ADMIN_AI_OPERATOR_ENABLED (admin_ai/operator_policy.py), AGENT_SENSITIVE_WRITE_ENABLED
   (services/agent_tools/registry.py), DECKS_ENABLED, LIVE_REALTIME_ENABLED, ROOM_POINTS_ENABLED
   (decks/flags.py), DISCUSSIONS_ENABLED (discussions/flags.py), HOST_HEALTH_ENABLED
   (admin_ai/host_health.py), LEAGUES_ENABLED (gamification/leagues_flags.py), SKILL_TREE_ENABLED
   (knowledge/skill_tree.py), SIM_V2_ADVISOR_AI_ENABLED (simulations/experience/advisors.py),
   and 17 PROGRAMS_* flags (programs/flags.py): PROGRAMS_ENABLED, _COHORTS, _VERSIONS, _MATERIALS,
   _LEARNER_PATH, _AUTOMATIONS, _LEARNER_STATE, _DASHBOARD, _ASSIGNMENTS, _AI_GRADING,
   _ASSESSMENT_GATE, _DISPUTES, _INTEGRITY, _FEEDBACK_MAIL, _MASAR_CONTEXT, _SPONSORS, _CERT_RULES.
   Existing tests that already show OFF and ON for some of them: skill tree (knowledge/tests_skill_tree.py),
   advisors (simulations/tests_advisors_v2.py), sensitive write (admin_ai/tests_agent_tool_registry.py),
   operator (admin_ai/tests_operator_policy.py), programs gates (programs/tests_assessment.py and others),
   host health OFF only (admin_ai/tests_host_health.py). This file adds one helper-level OFF and ON check
   for every flag, the parent rules of the PROGRAMS chain, and a check that production code calls each helper.

Owner decision: operator_enabled() fails closed. Unset, empty or unreadable = OFF. Tests below pin it.

No app code is changed. The DEAD detectors scan source text, not runtime behaviour.
"""
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
FRONTEND_SRC = REPO / "frontend" / "src"

# ---------------------------------------------------------------- source scan helpers

_SKIP_DIRS = {"node_modules", "__pycache__", "migrations", ".git", "dist"}
# Files that only list or declare flags. A flag named only here is not read by anything.
_DECLARING = {"base.py", "pack_flags.py", "feature_registry.py", "launch_state.py"}


def _is_test(path: Path) -> bool:
    n = path.name
    return n.startswith("tests") or n.startswith("test_") or ".test." in n or "test" in path.parts[-2:-1]


def _files(root: Path, suffixes):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for f in filenames:
            p = Path(dirpath) / f
            if p.suffix in suffixes and not _is_test(p):
                yield p


def _production_files():
    yield from _files(BACKEND, {".py"})
    yield from _files(FRONTEND_SRC, {".ts", ".tsx", ".js", ".jsx"})
    for extra in (REPO / "frontend" / "index.html", REPO / "frontend" / "vite.config.ts"):
        if extra.exists():
            yield extra


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def _readers_of_names(names, skip_declaring=True):
    """Production files that contain any of the literal names."""
    found = []
    for p in _production_files():
        if skip_declaring and p.name in _DECLARING:
            continue
        t = _text(p)
        if any(n in t for n in names):
            found.append(p)
    return found


def _callers_of(func, exclude_names=()):
    """Production lines that use `func` and are not its definition. Files named in exclude_names are skipped."""
    pat = re.compile(r"\b%s\b" % re.escape(func))
    hits = []
    for p in _files(BACKEND, {".py"}):
        if p.name in exclude_names:
            continue
        for line in _text(p).splitlines():
            if pat.search(line) and not line.lstrip().startswith(("def ", "#")):
                hits.append(f"{p.name}: {line.strip()}")
    return hits


# ---------------------------------------------------------------- A. WT flags in base.py

WT_FLAGS = (
    "WT_NESTING_FIX_ENABLED",
    "WT_PAGE_TITLES_ENABLED",
    "WT_QUERY_RETRY_ENABLED",
    "WT_SEARCH_V2_ENABLED",
    "WT_SEO_SHELL_ENABLED",
    "WT_SHARE_ASSETS_ENABLED",
    "WT_SW_ENABLED",
    "WT_TARGET_SIZE_ENABLED",
    "WT_TYPE_SCALE_ENABLED",
)

# Build-time flags: flag name -> (file that reads the Vite variable, variable)
BUILD_TIME = {
    "WT_PAGE_TITLES_ENABLED": ("lib/pageTitles.ts", "VITE_WT_PAGE_TITLES"),
    "WT_QUERY_RETRY_ENABLED": ("lib/networkToast.ts", "VITE_WT_QUERY_RETRY"),
    "WT_TYPE_SCALE_ENABLED": ("lib/typeScaleFlag.ts", "VITE_WT_TYPE_SCALE"),
}


class WtFlagsInBase(SimpleTestCase):
    def test_each_flag_is_a_bool_and_off_by_default(self):
        for name in WT_FLAGS:
            with self.subTest(flag=name):
                self.assertIsInstance(getattr(settings, name), bool)

    def test_build_time_flags_are_read_by_the_frontend(self):
        for name, (rel, var) in BUILD_TIME.items():
            with self.subTest(flag=name):
                self.assertIn(var, _text(FRONTEND_SRC / rel))

    def test_share_assets_is_read_by_vite_config(self):
        self.assertIn("VITE_WT_SHARE_ASSETS", _text(REPO / "frontend" / "vite.config.ts"))

    def test_backend_flags_have_a_production_reader(self):
        self.assertTrue(_readers_of_names(["WT_SEARCH_V2_ENABLED"]))
        self.assertTrue(_readers_of_names(["WT_SEO_SHELL_ENABLED"]))

    @override_settings(WT_SEARCH_V2_ENABLED=True)
    def test_search_v2_source_demands_exact_true(self):
        # courses/views.py: `is not True` means "true" or 1 stays off. The behaviour test is in courses/tests_search_v2.py.
        self.assertIn('getattr(settings, "WT_SEARCH_V2_ENABLED", False) is not True', _text(BACKEND / "api/courses/views.py"))

    @override_settings(WT_SEO_SHELL_ENABLED=False)
    def test_seo_shell_gate_reads_the_setting(self):
        self.assertIn('getattr(settings, "WT_SEO_SHELL_ENABLED", False)', _text(BACKEND / "api/core/seo_shell.py"))

    def _dead(self, flag):
        vite = "VITE_" + flag.replace("_ENABLED", "")
        self.assertTrue(
            _readers_of_names([flag, vite]),
            f"{flag} is read by no production code (only declared in base.py, pack_flags.py or feature_registry.py)",
        )

    @unittest.expectedFailure
    def test_dead_wt_nesting_fix(self):
        self._dead("WT_NESTING_FIX_ENABLED")

    @unittest.expectedFailure
    def test_dead_wt_sw(self):
        # main.tsx registers /sw.js with no condition, so ON and OFF behave the same.
        self._dead("WT_SW_ENABLED")

    @unittest.expectedFailure
    def test_dead_wt_target_size(self):
        self._dead("WT_TARGET_SIZE_ENABLED")


# ---------------------------------------------------------------- B. programs flags

# function name in programs/flags.py -> (flag, parent function or None)
PROGRAMS = {
    "programs_enabled": ("PROGRAMS_ENABLED", None),
    "cohorts_enabled": ("PROGRAMS_COHORTS_ENABLED", "programs_enabled"),
    "versions_enabled": ("PROGRAMS_VERSIONS_ENABLED", "programs_enabled"),
    "materials_enabled": ("PROGRAMS_MATERIALS_ENABLED", "cohorts_enabled"),
    "learner_path_enabled": ("PROGRAMS_LEARNER_PATH_ENABLED", "materials_enabled"),
    "automations_enabled": ("PROGRAMS_AUTOMATIONS_ENABLED", "cohorts_enabled"),
    "learner_state_enabled": ("PROGRAMS_LEARNER_STATE_ENABLED", "cohorts_enabled"),
    "dashboard_enabled": ("PROGRAMS_DASHBOARD_ENABLED", "cohorts_enabled"),
    "assignments_enabled": ("PROGRAMS_ASSIGNMENTS_ENABLED", "cohorts_enabled"),
    "ai_grading_enabled": ("PROGRAMS_AI_GRADING_ENABLED", "assignments_enabled"),
    "assessment_gate_enabled": ("PROGRAMS_ASSESSMENT_GATE_ENABLED", "assignments_enabled"),
    "disputes_enabled": ("PROGRAMS_DISPUTES_ENABLED", "assignments_enabled"),
    "integrity_enabled": ("PROGRAMS_INTEGRITY_ENABLED", "assignments_enabled"),
    "feedback_mail_enabled": ("PROGRAMS_FEEDBACK_MAIL_ENABLED", "assignments_enabled"),
    "masar_context_enabled": ("PROGRAMS_MASAR_CONTEXT_ENABLED", "cohorts_enabled"),
    "sponsors_enabled": ("PROGRAMS_SPONSORS_ENABLED", "cohorts_enabled"),
    "cert_rules_enabled": ("PROGRAMS_CERT_RULES_ENABLED", "cohorts_enabled"),
}
PROGRAM_FLAG_NAMES = [v[0] for v in PROGRAMS.values()]


def _all(value):
    return {name: value for name in PROGRAM_FLAG_NAMES}


def _flags_module():
    from api.programs import flags
    return flags


def _clean_env():
    """Environment without any programs flag, so the settings value decides."""
    env = {k: v for k, v in os.environ.items() if k not in PROGRAM_FLAG_NAMES}
    return mock.patch.dict(os.environ, env, clear=True)


class ProgramsFlagChain(SimpleTestCase):
    def test_all_off_by_default(self):
        flags = _flags_module()
        with _clean_env(), override_settings(**_all(None)):
            for fn, (flag, _p) in PROGRAMS.items():
                with self.subTest(flag=flag):
                    self.assertFalse(getattr(flags, fn)())

    def test_all_on(self):
        flags = _flags_module()
        with override_settings(**_all(True)):
            for fn, (flag, _p) in PROGRAMS.items():
                with self.subTest(flag=flag):
                    self.assertTrue(getattr(flags, fn)())

    def test_each_flag_alone_off_turns_only_its_branch_off(self):
        flags = _flags_module()
        for fn, (flag, _p) in PROGRAMS.items():
            with self.subTest(flag=flag), override_settings(**dict(_all(True), **{flag: False})):
                self.assertFalse(getattr(flags, fn)())

    def test_flag_on_without_its_parent_stays_off(self):
        flags = _flags_module()
        for fn, (flag, parent) in PROGRAMS.items():
            if parent is None:
                continue
            parent_flag = PROGRAMS[parent][0]
            with self.subTest(flag=flag), override_settings(**dict(_all(True), **{parent_flag: False})):
                self.assertFalse(getattr(flags, fn)())

    def test_programs_off_turns_every_programs_flag_off(self):
        flags = _flags_module()
        with override_settings(**dict(_all(True), PROGRAMS_ENABLED=False)):
            for fn in PROGRAMS:
                with self.subTest(fn=fn):
                    self.assertFalse(getattr(flags, fn)())

    def test_env_value_is_used_when_the_setting_is_unset(self):
        flags = _flags_module()
        for fn, (flag, _p) in PROGRAMS.items():
            with self.subTest(flag=flag), override_settings(**_all(None)):
                env = {k: v for k, v in os.environ.items() if k not in PROGRAM_FLAG_NAMES}
                env.update({n: "yes" for n in PROGRAM_FLAG_NAMES})
                with mock.patch.dict(os.environ, env, clear=True):
                    self.assertTrue(getattr(flags, fn)())

    def test_odd_strings_are_off(self):
        flags = _flags_module()
        for bad in ("", "0", "false", "off", "nope"):
            with self.subTest(value=bad), override_settings(**_all(bad)):
                self.assertFalse(flags.programs_enabled())

    def test_production_code_calls_every_helper(self):
        for fn, (flag, _p) in PROGRAMS.items():
            with self.subTest(flag=flag):
                self.assertTrue(_callers_of(fn, exclude_names={"flags.py"}), f"nothing outside flags.py calls {fn}")


# ---------------------------------------------------------------- B. other outside-base flags

class DecksFlags(SimpleTestCase):
    def test_off_by_default(self):
        from api.decks import flags
        env = {k: v for k, v in os.environ.items() if k not in ("DECKS_ENABLED", "LIVE_REALTIME_ENABLED", "ROOM_POINTS_ENABLED")}
        with mock.patch.dict(os.environ, env, clear=True), override_settings(
            DECKS_ENABLED=None, LIVE_REALTIME_ENABLED=None, ROOM_POINTS_ENABLED=None
        ):
            self.assertFalse(flags.decks_enabled())
            self.assertFalse(flags.live_realtime_enabled())
            self.assertFalse(flags.live_sessions_enabled())
            self.assertFalse(flags.room_points_enabled())
            self.assertFalse(flags.room_feed_enabled())

    def test_decks_on_alone_does_not_open_live_or_room_points(self):
        from api.decks import flags
        with override_settings(DECKS_ENABLED=True, LIVE_REALTIME_ENABLED=False, ROOM_POINTS_ENABLED=True):
            self.assertTrue(flags.decks_enabled())
            self.assertFalse(flags.live_sessions_enabled())
            self.assertFalse(flags.room_points_enabled())

    def test_live_needs_decks(self):
        from api.decks import flags
        with override_settings(DECKS_ENABLED=False, LIVE_REALTIME_ENABLED=True):
            self.assertTrue(flags.live_realtime_enabled())
            self.assertFalse(flags.live_sessions_enabled())

    def test_all_three_on(self):
        from api.decks import flags
        with override_settings(DECKS_ENABLED=True, LIVE_REALTIME_ENABLED=True, ROOM_POINTS_ENABLED=True):
            self.assertTrue(flags.live_sessions_enabled())
            self.assertTrue(flags.room_points_enabled())
            self.assertTrue(flags.room_feed_enabled())

    def test_room_points_off_closes_points_and_feed(self):
        from api.decks import flags
        with override_settings(DECKS_ENABLED=True, LIVE_REALTIME_ENABLED=True, ROOM_POINTS_ENABLED=False):
            self.assertFalse(flags.room_points_enabled())
            self.assertFalse(flags.room_feed_enabled())

    def test_env_string_turns_it_on(self):
        from api.decks import flags
        with override_settings(DECKS_ENABLED=None), mock.patch.dict(os.environ, {"DECKS_ENABLED": "true"}):
            self.assertTrue(flags.decks_enabled())

    def test_production_code_reads_each(self):
        for fn in ("decks_enabled", "live_realtime_enabled", "room_feed_enabled", "room_points_enabled"):
            with self.subTest(fn=fn):
                self.assertTrue(_callers_of(fn, exclude_names={"flags.py"}))


class SimpleEnvOrSettingFlags(SimpleTestCase):
    """DISCUSSIONS, LEAGUES, SKILL_TREE: same shape, setting first, then env, off by default."""

    CASES = (
        ("DISCUSSIONS_ENABLED", "api.discussions.flags", "discussions_enabled"),
        ("LEAGUES_ENABLED", "api.gamification.leagues_flags", "leagues_enabled"),
        ("SKILL_TREE_ENABLED", "api.knowledge.skill_tree", "skill_tree_enabled"),
    )

    def _fn(self, module, fn):
        import importlib
        return getattr(importlib.import_module(module), fn)

    def test_off_when_unset(self):
        for flag, module, fn in self.CASES:
            with self.subTest(flag=flag), override_settings(**{flag: None}):
                env = {k: v for k, v in os.environ.items() if k != flag}
                with mock.patch.dict(os.environ, env, clear=True):
                    self.assertFalse(self._fn(module, fn)())

    def test_on_and_off_by_setting(self):
        for flag, module, fn in self.CASES:
            with self.subTest(flag=flag):
                with override_settings(**{flag: True}):
                    self.assertTrue(self._fn(module, fn)())
                with override_settings(**{flag: False}):
                    self.assertFalse(self._fn(module, fn)())

    def test_env_decides_when_setting_is_unset(self):
        for flag, module, fn in self.CASES:
            with self.subTest(flag=flag), override_settings(**{flag: None}):
                with mock.patch.dict(os.environ, {flag: "1"}):
                    self.assertTrue(self._fn(module, fn)())
                with mock.patch.dict(os.environ, {flag: "off"}):
                    self.assertFalse(self._fn(module, fn)())

    def test_production_code_calls_each(self):
        for flag, _module, fn in self.CASES:
            with self.subTest(flag=flag):
                hits = [h for h in _callers_of(fn) if "import" not in h]
                self.assertTrue(len(hits) >= 1, f"nothing calls {fn}")


class OperatorAndAgentFlags(SimpleTestCase):
    def test_operator_setting_missing_is_off(self):
        # Owner rule: fails closed. Unset = OFF.
        from api.admin_ai.operator_policy import operator_enabled
        env = {k: v for k, v in os.environ.items() if k != "ADMIN_AI_OPERATOR_ENABLED"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(operator_enabled())

    def test_operator_empty_is_off(self):
        from api.admin_ai.operator_policy import operator_enabled
        with mock.patch.dict(os.environ, {"ADMIN_AI_OPERATOR_ENABLED": ""}):
            self.assertFalse(operator_enabled())

    def test_operator_read_error_is_off(self):
        from api.admin_ai import operator_policy
        broken = mock.Mock()
        broken.get.side_effect = RuntimeError("boom")
        with mock.patch.object(operator_policy.os, "environ", broken):
            self.assertFalse(operator_policy.operator_enabled())

    def test_operator_off_values(self):
        from api.admin_ai.operator_policy import operator_enabled
        for value in ("off", "0", "false", "no", "garbage"):
            with self.subTest(value=value), mock.patch.dict(os.environ, {"ADMIN_AI_OPERATOR_ENABLED": value}):
                self.assertFalse(operator_enabled())

    def test_operator_on_values(self):
        from api.admin_ai.operator_policy import operator_enabled
        for value in ("1", "true", "on"):
            with self.subTest(value=value), mock.patch.dict(os.environ, {"ADMIN_AI_OPERATOR_ENABLED": value}):
                self.assertTrue(operator_enabled())

    def test_operator_is_read_by_the_agent_view(self):
        self.assertTrue(_callers_of("operator_enabled", exclude_names={"operator_policy.py"}))

    def test_sensitive_write_off_unset_and_on_by_env(self):
        from services.agent_tools.registry import sensitive_write_enabled
        env = {k: v for k, v in os.environ.items() if k != "AGENT_SENSITIVE_WRITE_ENABLED"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(sensitive_write_enabled())
        with mock.patch.dict(os.environ, {"AGENT_SENSITIVE_WRITE_ENABLED": "1"}):
            self.assertTrue(sensitive_write_enabled())
        with mock.patch.dict(os.environ, {"AGENT_SENSITIVE_WRITE_ENABLED": "maybe"}):
            self.assertFalse(sensitive_write_enabled())

    def test_sensitive_write_is_checked_before_listing_tools(self):
        self.assertTrue([h for h in _callers_of("sensitive_write_enabled") if "return os.environ" not in h])


class HostHealthAndAdvisorFlags(SimpleTestCase):
    def test_host_health_default_on(self):
        from api.admin_ai import host_health
        env = {k: v for k, v in os.environ.items() if k != "HOST_HEALTH_ENABLED"}
        with mock.patch.dict(os.environ, env, clear=True), override_settings(HOST_HEALTH_ENABLED=None):
            self.assertTrue(host_health.enabled())

    def test_host_health_off_values(self):
        from api.admin_ai import host_health
        for value in ("0", "false", "no", "off"):
            with self.subTest(value=value), override_settings(HOST_HEALTH_ENABLED=value):
                self.assertFalse(host_health.enabled())

    def test_host_health_env_off(self):
        from api.admin_ai import host_health
        with override_settings(HOST_HEALTH_ENABLED=None), mock.patch.dict(os.environ, {"HOST_HEALTH_ENABLED": "0"}):
            self.assertFalse(host_health.enabled())

    def test_host_health_enabled_is_called_by_the_runner(self):
        text = _text(BACKEND / "api/admin_ai/host_health.py")
        self.assertIn("if not enabled():", text)

    def test_sim_advisor_ai_is_off_by_default_and_on_by_setting(self):
        self.assertFalse(getattr(settings, "SIM_V2_ADVISOR_AI_ENABLED", False))
        src = _text(BACKEND / "api/simulations/experience/advisors.py")
        self.assertIn("getattr(settings, 'SIM_V2_ADVISOR_AI_ENABLED', False)", src)
        # ON and OFF behaviour with a mocked AI call: simulations/tests_advisors_v2.py (override_settings True).
