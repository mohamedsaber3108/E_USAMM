"""P09-S2-T01: the Trivy, Semgrep and Gitleaks release gate script."""
import importlib.util
import io
import json
import tempfile
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

from django.test import SimpleTestCase

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "release_gate.py"
spec = importlib.util.spec_from_file_location("release_gate", SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

TODAY = date(2026, 12, 10)
TRIVY = {"Results": [{"Target": "requirements", "Vulnerabilities": [
    {"PkgName": "foo", "VulnerabilityID": "CVE-2026-1", "Severity": "HIGH"},
    {"PkgName": "bar", "VulnerabilityID": "CVE-2026-2", "Severity": "LOW"}]}]}
SEMGREP = {"results": [
    {"check_id": "rule.a", "path": "a.py", "start": {"line": 3}, "extra": {"severity": "ERROR"}},
    {"check_id": "rule.b", "path": "b.py", "start": {"line": 9}, "extra": {"severity": "WARNING"}}]}
GITLEAKS = [{"RuleID": "aws-key", "File": "x.env", "StartLine": 2, "Secret": "do-not-print-me"}]


class ReleaseGateTests(SimpleTestCase):
    def _run(self, allow=None, allow_missing=True, **reports):
        with tempfile.TemporaryDirectory() as d:
            args = ["--allowlist", str(Path(d) / "none.json")]
            if allow_missing:
                args.append("--allow-missing")
            for flag, data in reports.items():
                path = Path(d) / f"{flag}.json"
                path.write_text(json.dumps(data))
                args += [f"--{flag}", str(path)]
            if allow is not None:
                (Path(d) / "allow.json").write_text(json.dumps(allow))
                args[1] = str(Path(d) / "allow.json")
            out = io.StringIO()
            with redirect_stdout(out):
                code = gate.main(args, today=TODAY)
            return code, out.getvalue()

    def test_no_report_is_bad_input(self):
        self.assertEqual(gate.main([], today=TODAY), 2)

    def test_trivy_high_fails_and_low_is_ignored(self):
        code, out = self._run(trivy=TRIVY)
        self.assertEqual(code, 1)
        self.assertIn("CVE-2026-1", out)
        self.assertNotIn("CVE-2026-2", out)

    def test_semgrep_error_fails_warning_ignored(self):
        code, out = self._run(semgrep=SEMGREP)
        self.assertEqual(code, 1)
        self.assertIn("a.py:3", out)
        self.assertNotIn("b.py", out)

    def test_gitleaks_fails_and_never_prints_the_secret(self):
        code, out = self._run(gitleaks=GITLEAKS)
        self.assertEqual(code, 1)
        self.assertNotIn("do-not-print-me", out)

    def test_allow_list_with_future_expiry_passes(self):
        allow = {"allow": [{"id": "CVE-2026-1", "reason": "ADR-P09-010", "expires": "2027-01-01"}]}
        self.assertEqual(self._run(allow=allow, trivy=TRIVY)[0], 0)

    def test_expired_allow_entry_does_not_pass(self):
        allow = {"allow": [{"id": "CVE-2026-1", "reason": "ADR-P09-010", "expires": "2026-12-01"}]}
        self.assertEqual(self._run(allow=allow, trivy=TRIVY)[0], 1)

    def test_missing_tool_fails_closed_by_default(self):
        code, out = self._run(allow_missing=False, trivy={"Results": []})
        self.assertEqual(code, 1)
        self.assertIn("semgrep: NOT-TESTED", out)
        self.assertIn("gitleaks: NOT-TESTED", out)

    def test_allow_missing_opts_out_but_still_prints_not_tested(self):
        code, out = self._run(allow_missing=True, trivy={"Results": []})
        self.assertEqual(code, 0)
        self.assertIn("semgrep: NOT-TESTED", out)

    def test_all_three_clean_passes_by_default(self):
        code, _ = self._run(allow_missing=False, trivy={"Results": []}, semgrep={"results": []}, gitleaks=[])
        self.assertEqual(code, 0)
