"""Checks the rq worker systemd unit file text. Reads files only."""
import re
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[3]
WORKER = ROOT / "deploy" / "systemd" / "eusam-rq-worker.service"
BACKEND = ROOT / "eusam-backend.service"
VENV_PY = "/home/ubuntu/.openclaw/workspace-architect/E-USAM/backend/.venv/bin/python"

SECRET_PATTERNS = [
    r"AKIA[0-9A-Z]{16}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(?i)(secret|password|passwd|token|api[_-]?key)\s*=\s*\S",
    r"sk-[A-Za-z0-9]{20,}",
]


def parse(text):
    """Return {section: {key: [values]}}; ignores comments and blanks."""
    out, section = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            out.setdefault(section, {})
            continue
        key, _, val = line.partition("=")
        out[section].setdefault(key.strip(), []).append(val.strip())
    return out


SYNTH_SERVICE = WORKER.parent / "eusam-synthetic.service"
SYNTH_TIMER = WORKER.parent / "eusam-synthetic.timer"


class SyntheticUnitTests(SimpleTestCase):
    def setUp(self):
        self.service_text = SYNTH_SERVICE.read_text()
        self.timer_text = SYNTH_TIMER.read_text()
        self.service = parse(self.service_text)
        self.timer = parse(self.timer_text)
        self.worker = parse(WORKER.read_text())

    def test_service_is_oneshot(self):
        self.assertEqual(self.service["Service"]["Type"], ["oneshot"])

    def test_exec_start_runs_synthetic_checks_with_same_venv(self):
        self.assertEqual(
            self.service["Service"]["ExecStart"],
            [VENV_PY + " manage.py run_synthetic_checks"],
        )

    def test_same_user_dir_and_settings_as_worker(self):
        for key in ("User", "Group", "WorkingDirectory"):
            self.assertEqual(self.service["Service"][key], self.worker["Service"][key])
        self.assertIn(
            '"DJANGO_SETTINGS_MODULE=config.settings.production"',
            self.service["Service"]["Environment"],
        )

    def test_timeout_and_two_env_files(self):
        svc = self.service["Service"]
        self.assertEqual(svc["TimeoutStartSec"], ["120"])
        self.assertEqual(len(svc["EnvironmentFile"]), 2)
        self.assertEqual(svc["EnvironmentFile"][0], "-/etc/eusam/ai-vault.env")
        self.assertTrue(svc["EnvironmentFile"][1].startswith("-/"))
        self.assertTrue(svc["EnvironmentFile"][1].endswith("/backend/.env"))

    def test_timer_every_five_minutes_and_targets_service(self):
        self.assertEqual(self.timer["Timer"]["OnUnitActiveSec"], ["5min"])
        self.assertEqual(self.timer["Timer"]["Unit"], ["eusam-synthetic.service"])
        self.assertEqual(self.timer["Install"]["WantedBy"], ["timers.target"])

    def test_no_secret_text(self):
        for text in (self.service_text, self.timer_text):
            for pat in SECRET_PATTERNS:
                self.assertIsNone(re.search(pat, text), pat)

    def test_readme_has_install_steps(self):
        readme = (WORKER.parent / "README.md").read_text()
        self.assertIn("enable --now eusam-synthetic.timer", readme)


class RqWorkerUnitTests(SimpleTestCase):
    def setUp(self):
        self.text = WORKER.read_text()
        self.unit = parse(self.text)
        self.backend = parse(BACKEND.read_text())

    def test_exec_start_uses_venv_python_and_rqworker_default(self):
        exec_start = self.unit["Service"]["ExecStart"]
        self.assertEqual(len(exec_start), 1)
        self.assertEqual(exec_start[0], VENV_PY + " manage.py rqworker default")

    def test_same_working_dir_user_and_settings_as_backend(self):
        for key in ("WorkingDirectory", "User", "Group"):
            self.assertEqual(self.unit["Service"][key], self.backend["Service"][key])
        settings_line = '"DJANGO_SETTINGS_MODULE=config.settings.production"'
        self.assertIn(settings_line, self.unit["Service"]["Environment"])
        self.assertIn(settings_line, self.backend["Service"]["Environment"])

    def test_venv_is_under_working_dir(self):
        wd = self.unit["Service"]["WorkingDirectory"][0]
        self.assertEqual(VENV_PY, wd + "/.venv/bin/python")

    def test_restart_always(self):
        self.assertEqual(self.unit["Service"]["Restart"], ["always"])

    def test_memory_limits(self):
        svc = self.unit["Service"]
        self.assertEqual(svc["MemoryHigh"], ["768M"])
        self.assertEqual(svc["MemoryMax"], ["1G"])

    def test_hardening(self):
        svc = self.unit["Service"]
        self.assertEqual(svc["NoNewPrivileges"], ["true"])
        self.assertEqual(svc["PrivateTmp"], ["true"])

    def test_readme_header_and_env_mode(self):
        readme = (WORKER.parent / "README.md").read_text()
        self.assertEqual(
            readme.splitlines()[0], "Do not run until the owner decides."
        )
        self.assertIn("0640, owned by root:ubuntu", readme)
        for word in ("MemoryHigh", "MemoryMax", "NoNewPrivileges", "PrivateTmp"):
            self.assertIn(word, readme)

    def test_after_and_wants_redis(self):
        self.assertIn("redis.service", self.unit["Unit"]["After"][0].split())
        self.assertIn("redis.service", self.unit["Unit"]["Wants"][0].split())

    def test_env_file_is_a_path_only(self):
        self.assertEqual(
            self.unit["Service"]["EnvironmentFile"], ["-/etc/eusam/ai-vault.env"]
        )

    def test_no_secret_text(self):
        for pat in SECRET_PATTERNS:
            self.assertIsNone(re.search(pat, self.text), pat)

    def test_secret_scan_catches_bad_inputs(self):
        bad = [
            "Environment=AWS_KEY=AKIAABCDEFGHIJKLMNOP",
            "Environment=API_KEY=abc",
            "Environment=PASSWORD=hunter2",
            "-----BEGIN RSA PRIVATE KEY-----",
        ]
        for sample in bad:
            self.assertTrue(any(re.search(p, sample) for p in SECRET_PATTERNS), sample)

    def test_parser_nearby_inputs(self):
        # Comments, blanks and a missing Restart are handled.
        p = parse("# c\n\n[Service]\nRestart=on-failure\n")
        self.assertEqual(p["Service"]["Restart"], ["on-failure"])
        p = parse("[Service]\nExecStart=/x/python manage.py rqworker high\n")
        self.assertNotEqual(
            p["Service"]["ExecStart"][0], VENV_PY + " manage.py rqworker default"
        )
        self.assertNotIn("Restart", p["Service"])
