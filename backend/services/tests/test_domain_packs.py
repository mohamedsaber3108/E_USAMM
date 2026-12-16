"""P23-A3-T1: docs/content/domain_packs.json is draft data and only names real patterns and elements."""

import json
from pathlib import Path

from django.test import SimpleTestCase

from services import card_patterns as pat
from services.card_elements import is_known

PACK_FILE = Path(__file__).resolve().parents[3] / "docs" / "content" / "domain_packs.json"
SPEC_DOMAINS = 11  # pack 05 section A3 table


class DomainPackTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.data = json.loads(PACK_FILE.read_text(encoding="utf-8"))
        cls.packs = cls.data["packs"]

    def test_file_is_draft_and_not_published(self):
        self.assertEqual(self.data["status"], "draft")
        self.assertIs(self.data["published"], False)
        self.assertIs(self.data["owner_approved"], False)
        self.assertEqual(self.data["ar_status"], "machine_drafted_needs_review")

    def test_eleven_unique_packs(self):
        ids = [p["id"] for p in self.packs]
        self.assertEqual(len(ids), SPEC_DOMAINS)
        self.assertEqual(len(set(ids)), SPEC_DOMAINS)

    def test_patterns_and_elements_exist(self):
        for p in self.packs:
            self.assertTrue(p["patterns"] and p["elements"], p["id"])
            for pid in p["patterns"]:
                self.assertIn(pid, pat.PATTERNS, f"{p['id']}: {pid}")
            for eid in p["elements"]:
                self.assertTrue(is_known(eid), f"{p['id']}: {eid}")

    def test_en_ar_parity(self):
        for p in self.packs:
            self.assertTrue(p["name"]["en"].strip() and p["name"]["ar"].strip(), p["id"])
            self.assertEqual(bool(p["notes"]["en"].strip()), bool(p["notes"]["ar"].strip()), p["id"])
