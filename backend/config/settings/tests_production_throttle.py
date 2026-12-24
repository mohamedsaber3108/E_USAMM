"""Production must not lock out visitors who share one IP address (mobile networks, campuses)."""

import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

BACKEND = Path(__file__).resolve().parents[2]
CODE = (
    "import json; from config.settings import base, production as p; "
    "print('RATES=' + json.dumps(dict(p.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'])))"
)
PER_MINUTE = {"min": 1, "m": 1, "hour": 60, "h": 60, "day": 1440, "d": 1440}


def _production_rates():
    env = {
        **os.environ,
        "SECRET_KEY": "test-only",
        "DJANGO_ENV": "production",
        "POSTGRES_PASSWORD": os.environ.get("POSTGRES_PASSWORD") or "test-only",
    }
    env.pop("DRF_THROTTLE_ANON", None)
    env.pop("DRF_THROTTLE_USER", None)
    done = subprocess.run([sys.executable, "-c", CODE], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=60)
    lines = [x for x in done.stdout.splitlines() if x.startswith("RATES=")]
    assert lines, done.stderr[-800:]
    return json.loads(lines[-1][len("RATES="):])


class ProductionThrottleTests(SimpleTestCase):
    def test_visitors_get_a_per_minute_limit(self):
        rates = _production_rates()
        for scope, floor in (("anon", 100), ("user", 300)):
            count, period = rates[scope].split("/")
            self.assertGreaterEqual(int(count) / PER_MINUTE[period], floor, f"{scope}={rates[scope]}")

    def test_every_base_scope_exists_in_production(self):
        from config.settings import base

        missing = set(base.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]) - set(_production_rates())
        self.assertEqual(missing, set())
