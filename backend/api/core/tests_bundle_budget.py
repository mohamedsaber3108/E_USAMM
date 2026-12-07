"""P09-S2-T14: the bundle budget script."""
import importlib.util
import json
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "bundle_budget.py"
spec = importlib.util.spec_from_file_location("bundle_budget", SCRIPT)
bb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bb)


class BundleBudgetTests(SimpleTestCase):
    def _run(self, budget, files, extra=()):
        with tempfile.TemporaryDirectory() as d:
            assets = Path(d) / "dist" / "assets"
            assets.mkdir(parents=True)
            for name, size in files.items():
                # random-looking bytes do not compress, so gzip size is near the raw size
                (assets / name).write_bytes(__import__("os").urandom(size))
            bfile = Path(d) / "b.json"
            bfile.write_text(json.dumps(budget))
            return bb.main(["--dist", str(Path(d) / "dist"), "--budget", str(bfile), *extra])

    def test_under_budget_passes(self):
        self.assertEqual(self._run({"max_total_kb": 10, "max_file_kb": 5}, {"a-AbCdEf12.js": 2048}), 0)

    def test_one_big_file_fails(self):
        self.assertEqual(self._run({"max_total_kb": 100, "max_file_kb": 5}, {"a-AbCdEf12.js": 8192}), 1)

    def test_total_over_fails(self):
        files = {"a-AbCdEf12.js": 3000, "b-AbCdEf12.css": 3000}
        self.assertEqual(self._run({"max_total_kb": 4, "max_file_kb": 5}, files), 1)

    def test_override_allows_named_chunk(self):
        budget = {"max_total_kb": 100, "max_file_kb": 5, "file_overrides": {"editor": 20}}
        self.assertEqual(self._run(budget, {"editor-AbCdEf12.js": 8192}), 0)

    def test_report_mode_never_fails(self):
        self.assertEqual(self._run({"max_total_kb": 1, "max_file_kb": 1}, {"a-AbCdEf12.js": 8192}, ["--report"]), 0)

    def test_missing_dist_is_bad_input(self):
        self.assertEqual(bb.main(["--dist", "/nonexistent-dist"]), 2)

    def test_prefix(self):
        self.assertEqual(bb.prefix("index-CNu-jykJ.js"), "index")
