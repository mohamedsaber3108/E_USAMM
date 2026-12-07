"""P16 T6: canon file and the idempotent seed_knowledge_canon command."""

import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from api.knowledge.management.commands.seed_knowledge_canon import CANON_PATH, load_canon
from api.knowledge.models import KnowledgeSource


def run(*args):
    out = StringIO()
    call_command("seed_knowledge_canon", *args, stdout=out)
    return out.getvalue()


class CanonSeedTests(TestCase):
    def test_canon_file_is_valid_and_has_no_rights_above_metadata_only(self):
        data = load_canon()
        self.assertGreater(len(data["sources"]), 40)
        for row in data["sources"]:
            self.assertNotIn("allowed_use", row)
            self.assertNotIn("visibility", row)
        titles = [r["title"].lower() for r in data["sources"]]
        self.assertEqual(len(titles), len(set(titles)))

    def test_run_twice_creates_no_new_rows_second_time(self):
        run()
        n = KnowledgeSource.objects.count()
        out = run()
        self.assertEqual(KnowledgeSource.objects.count(), n)
        self.assertIn("created=0", out)
        self.assertIn("filled=0", out)

    def test_every_row_is_metadata_only_and_unreviewed(self):
        run()
        canon_titles = {r["title"].lower() for r in load_canon()["sources"]}
        created = [s for s in KnowledgeSource.objects.all() if s.title.lower() in canon_titles]
        self.assertTrue(created)
        for s in created:
            self.assertEqual(s.allowed_use, "metadata_only")
            self.assertEqual(s.visibility, "internal")
            self.assertIsNone(s.rights_reviewed_at)

    def test_dry_run_writes_nothing(self):
        before = list(KnowledgeSource.objects.values_list("pk", "updated_at"))
        out = run("--dry-run")
        self.assertIn("DRY RUN", out)
        self.assertIn("created=", out)
        self.assertEqual(list(KnowledgeSource.objects.values_list("pk", "updated_at")), before)

    def test_admin_edit_is_kept_and_empty_field_is_filled(self):
        row = [r for r in load_canon()["sources"] if r.get("url") == "https://docs.docker.com/"][0]
        src = KnowledgeSource.objects.create(
            title="Admin renamed", url=row["url"], publisher="Admin publisher",
        )
        run()
        src.refresh_from_db()
        self.assertEqual(src.title, "Admin renamed")
        self.assertEqual(src.publisher, "Admin publisher")
        self.assertEqual(src.license, row["license"])  # was empty, now filled
        self.assertEqual(src.allowed_use, "metadata_only")
        self.assertEqual(KnowledgeSource.objects.filter(url=row["url"]).count(), 1)

    def test_existing_reviewed_level_is_not_lowered_or_raised(self):
        row = load_canon()["sources"][0]
        src = KnowledgeSource.objects.create(title=row["title"], allowed_use="quote_with_attribution")
        run()
        src.refresh_from_db()
        self.assertEqual(src.allowed_use, "quote_with_attribution")

    def test_bad_file_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text(json.dumps({"sources": [{"title": "x", "source_type": "nope"}]}))
            with self.assertRaises(CommandError):
                run("--file", str(p))
            p.write_text("not json")
            with self.assertRaises(CommandError):
                run("--file", str(p))

    def test_canon_path_exists(self):
        self.assertTrue(CANON_PATH.exists())
