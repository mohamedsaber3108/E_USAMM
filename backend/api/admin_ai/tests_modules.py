"""P06 S2 T08: module registry drives sidebar visibility."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai import modules
from api.admin_ai.flags import MODULES
from api.admin_ai.models import FeatureFlag

User = get_user_model()
URL = "/api/v1/admin/modules/"
PASSWORD = "Str0ng-Test-Pass!42"


def _vis(res, key):
    return next(m for m in res.json()["modules"] if m["key"] == key)


class ModuleRegistryTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.client = APIClient()

    def test_staff_only(self):
        self.assertIn(self.client.get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_every_flag_in_registry_is_a_known_module(self):
        known = {k for k, _g, _d in MODULES}
        for m in modules.REGISTRY:
            self.assertTrue(m.flag is None or m.flag in known, m.key)

    def test_all_visible_by_default(self):
        self.client.force_authenticate(self.staff)
        self.assertTrue(all(m["visible"] for m in self.client.get(URL).json()["modules"]))

    def test_disabled_flag_hides_item_and_kill_switch_too(self):
        FeatureFlag.objects.create(key="bundles", enabled=False)
        FeatureFlag.objects.create(key="roadmaps", enabled=True, kill_switch=True)
        self.client.force_authenticate(self.staff)
        res = self.client.get(URL)
        self.assertEqual(_vis(res, "bundles"), {"key": "bundles", "visible": False, "reason": "disabled"})
        self.assertFalse(_vis(res, "roadmaps")["visible"])
        self.assertTrue(_vis(res, "courses")["visible"])

    def test_failing_health_check_hides_item(self):
        def boom():
            raise RuntimeError("down")

        reg = (modules.AdminModule("a", health=lambda: False), modules.AdminModule("b", health=boom),
               modules.AdminModule("c", health=lambda: True))
        with mock.patch.object(modules, "REGISTRY", reg):
            out = {m["key"]: m for m in modules.module_status()}
        self.assertEqual(out["a"]["reason"], "unhealthy")
        self.assertEqual(out["b"]["reason"], "unhealthy")
        self.assertTrue(out["c"]["visible"])
