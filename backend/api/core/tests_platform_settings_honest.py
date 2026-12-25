"""E0-7 guard: settings shown as 'not connected' must really be unread,
and every connected field must still be editable."""
import pathlib
import re

from django.test import SimpleTestCase

from api.core.admin import INACTIVE_PLATFORM_SETTINGS, PlatformSettingsAdmin
from api.core.models import PlatformSettings

BACKEND = pathlib.Path(__file__).resolve().parents[2]
SKIP = ("migrations", ".venv", "tests", "core/models.py", "core/admin.py",
        "admin_settings_service.py")


def _readers(name):
    pat = re.compile(rf"\b{re.escape(name)}\b")
    hits = []
    for path in BACKEND.rglob("*.py"):
        rel = path.relative_to(BACKEND).as_posix()
        if any(s in rel for s in SKIP):
            continue
        if pat.search(path.read_text(encoding="utf-8", errors="ignore")):
            hits.append(rel)
    return hits


class PlatformSettingsHonestTests(SimpleTestCase):
    def test_inactive_fields_exist(self):
        names = {f.name for f in PlatformSettings._meta.fields}
        self.assertFalse(set(INACTIVE_PLATFORM_SETTINGS) - names)

    def test_inactive_fields_have_no_reader(self):
        wired = {n: _readers(n) for n in INACTIVE_PLATFORM_SETTINGS}
        wired = {n: r for n, r in wired.items() if r}
        self.assertEqual(
            wired, {},
            "These fields are read now: move them out of INACTIVE_PLATFORM_SETTINGS",
        )

    def test_inactive_fields_are_read_only(self):
        self.assertEqual(
            set(PlatformSettingsAdmin.readonly_fields), set(INACTIVE_PLATFORM_SETTINGS)
        )
