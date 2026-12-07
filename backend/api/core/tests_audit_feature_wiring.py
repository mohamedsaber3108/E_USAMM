import json
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from api.billing.models import FeatureDefinition
from api.core import feature_registry
from api.core.feature_registry import Feature
from api.core.management.commands.audit_feature_wiring import flag_state


def _frontend(nav="'/good'", admin="'/admin/good'"):
    root = Path(tempfile.mkdtemp())
    (root / "src/components").mkdir(parents=True)
    (root / "src/admin/design").mkdir(parents=True)
    (root / "src/components/Navbar.tsx").write_text(f"const l = [{nav}];")
    (root / "src/admin/design/navConfig.ts").write_text(f"const a = [{admin}];")
    return str(root)


def _run(registry, *args, frontend=None):
    out = StringIO()
    code = 0
    extra = ["--frontend-dir", frontend or _frontend()]
    with mock.patch.object(feature_registry, "REGISTRY", registry):
        try:
            call_command("audit_feature_wiring", *args, *extra, stdout=out)
        except SystemExit as exc:
            code = exc.code
    return out.getvalue(), code


GOOD = Feature("good", "FAKE_FLAG_X", "/api/v1/health/", "/good", "/admin/good", "fake.key")
BAD_URL = Feature("bad_url", None, "/api/v1/nope-nope/")
OPT_URL = Feature("opt_url", None, "/api/v1/nope-nope/", optional=True)


class AuditFeatureWiringTests(TestCase):
    def setUp(self):
        FeatureDefinition.objects.create(key="fake.key", name="Fake")

    def test_pass_only_exits_zero(self):
        out, code = _run([GOOD])
        self.assertIn("PASS good:", out)
        self.assertIn("SUMMARY|audit_feature_wiring pass=1 warn=0 fail=0", out)
        self.assertEqual(code, 0)

    def test_missing_url_fails_and_exits_one(self):
        out, code = _run([GOOD, BAD_URL])
        self.assertIn("FAIL bad_url: url /api/v1/nope-nope/ does not resolve", out)
        self.assertIn("pass=1 warn=0 fail=1", out)
        self.assertEqual(code, 1)

    def test_optional_missing_is_warn_and_exit_zero_without_strict(self):
        out, code = _run([GOOD, OPT_URL])
        self.assertIn("WARN opt_url:", out)
        self.assertIn("(optional, open PR)", out)
        self.assertIn("pass=1 warn=1 fail=0", out)
        self.assertEqual(code, 0)

    def test_strict_makes_warn_exit_one(self):
        out, code = _run([GOOD, OPT_URL], "--strict")
        self.assertIn("pass=1 warn=1 fail=0", out)
        self.assertEqual(code, 1)

    def test_nav_admin_and_package_checks(self):
        bad = Feature("bad", None, None, "/missing", "/admin/missing", "no.such.key")
        out, code = _run([bad])
        self.assertIn("nav /missing not in", out)
        self.assertIn("admin page /admin/missing not in navConfig.ts", out)
        self.assertIn("package key no.such.key not in FeatureDefinition", out)
        self.assertEqual(code, 1)

    def test_frontend_missing_is_one_warn_and_skip_flag_removes_it(self):
        nowhere = tempfile.mkdtemp()
        out, code = _run([GOOD], frontend=nowhere)
        self.assertIn("WARN frontend_source:", out)
        self.assertIn("pass=1 warn=1 fail=0", out)
        out2, code2 = _run([GOOD], "--skip-frontend", "--strict", frontend=nowhere)
        self.assertNotIn("frontend_source", out2)
        self.assertEqual(code2, 0)

    def test_json_output(self):
        out, code = _run([GOOD, BAD_URL], "--json")
        data = json.loads(out)
        self.assertEqual(data["summary"], {"pass": 1, "warn": 0, "fail": 1, "strict": False})
        self.assertEqual({r["name"]: r["status"] for r in data["results"]}, {"good": "PASS", "bad_url": "FAIL"})
        self.assertEqual(code, 1)

    def test_flag_value_is_never_printed(self):
        with override_settings(FAKE_FLAG_X="super-secret-value"):
            out, _ = _run([GOOD])
        self.assertIn("FAKE_FLAG_X=on", out)
        self.assertNotIn("super-secret-value", out)

    def test_flag_state_values(self):
        with override_settings(FAKE_A=True, FAKE_B=False, FAKE_C="off"):
            self.assertEqual(flag_state("FAKE_A"), "on")
            self.assertEqual(flag_state("FAKE_B"), "off")
            self.assertEqual(flag_state("FAKE_C"), "off")
        self.assertEqual(flag_state("FAKE_NOT_SET_ANYWHERE"), "unset")

    def test_real_registry_has_unique_names(self):
        names = [f.name for f in feature_registry.REGISTRY]
        self.assertEqual(len(names), len(set(names)))
