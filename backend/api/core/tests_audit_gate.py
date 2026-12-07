"""P09-S2-T02: the dependency audit gate script."""
import importlib.util
import json
import tempfile
from datetime import date
from pathlib import Path

from django.test import SimpleTestCase

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "audit_gate.py"
spec = importlib.util.spec_from_file_location("audit_gate", SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

TODAY = date(2026, 12, 7)
PIP = {"dependencies": [{"name": "foo", "version": "1", "vulns": [{"id": "PYSEC-1", "aliases": ["CVE-2026-1"]}]}]}
NPM = {"vulnerabilities": {
    "bar": {"severity": "high", "via": [{"url": "https://github.com/advisories/GHSA-aaaa-bbbb-cccc"}]},
    "low": {"severity": "low", "via": []},
}}


class AuditGateTests(SimpleTestCase):
    def _run(self, pip=None, npm=None, allow=None):
        with tempfile.TemporaryDirectory() as d:
            args = []
            for flag, data, name in (("--pip", pip, "p.json"), ("--npm", npm, "n.json"), ("--allowlist", allow, "a.json")):
                if data is not None:
                    (Path(d) / name).write_text(json.dumps(data))
                    args += [flag, str(Path(d) / name)]
            if allow is None:
                args += ["--allowlist", str(Path(d) / "none.json")]
            return gate.main(args, today=TODAY)

    def test_clean_report_passes(self):
        self.assertEqual(self._run(pip={"dependencies": []}, npm={"vulnerabilities": {}}), 0)

    def test_pip_finding_fails(self):
        self.assertEqual(self._run(pip=PIP), 1)

    def test_npm_low_ignored_high_fails(self):
        self.assertEqual(self._run(npm={"vulnerabilities": {"low": NPM["vulnerabilities"]["low"]}}), 0)
        self.assertEqual(self._run(npm=NPM), 1)

    def test_allowlist_by_alias_and_ghsa(self):
        allow = {"allow": [
            {"id": "cve-2026-1", "reason": "no fix, not reachable", "expires": "2027-01-01"},
            {"id": "PYSEC-1", "reason": "same", "expires": "2027-01-01"},
            {"id": "GHSA-aaaa-bbbb-cccc", "reason": "dev only", "expires": "2027-01-01"},
        ]}
        self.assertEqual(self._run(pip=PIP, npm=NPM, allow=allow), 0)

    def test_expired_entry_allows_nothing(self):
        allow = {"allow": [{"id": "PYSEC-1", "reason": "old", "expires": "2026-01-01"},
                           {"id": "CVE-2026-1", "reason": "old", "expires": "2026-01-01"}]}
        self.assertEqual(self._run(pip=PIP, allow=allow), 1)

    def test_entry_without_reason_is_bad_input(self):
        allow = {"allow": [{"id": "PYSEC-1", "reason": " ", "expires": "2027-01-01"}]}
        self.assertEqual(self._run(pip=PIP, allow=allow), 2)

    def test_missing_report_is_bad_input(self):
        self.assertEqual(gate.main(["--pip", "/nonexistent/p.json"], today=TODAY), 2)
