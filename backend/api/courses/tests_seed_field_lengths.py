"""Seed commands must fit the model column sizes.

SQLite ignores CharField.max_length. Postgres (live) raises
StringDataRightTruncation. So this test runs every seed command on the test
database and checks the length of every string in every saved row.
It also looks for stray LLM notes inside Arabic fields.
"""
import contextlib
import io
import re
import sys
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import models as dj_models
from django.test import TestCase

from api.courses.models import (
    Card,
    Course,
    CourseAssessment,
    AssessmentQuestion,
    CourseCategory,
    CourseModule,
    LearningObjective,
    Lesson,
)

COMMANDS_DIR = Path(__file__).parent / "management" / "commands"

CHECKED_MODELS = (
    CourseCategory,
    Course,
    CourseModule,
    Lesson,
    LearningObjective,
    Card,
    CourseAssessment,
    AssessmentQuestion,
)

# Meta text a language model leaves behind. Matched in *_ar fields only.
STRAY_NOTE = re.compile(
    r"(?i)\b(note:|here is|here's|translation|translated|as an ai|sure[,!])"
)


def seed_command_names():
    # seed_pilot_scenes needs --slugs, so it cannot run with no arguments.
    names = sorted(
        p.stem for p in COMMANDS_DIR.glob("seed_*.py") if p.stem != "seed_pilot_scenes"
    )
    return names


def _where(row):
    course = getattr(row, "course", None)
    slug = getattr(course, "slug", None) or getattr(row, "slug", "")
    return f"course={slug} card_id={getattr(row, 'card_id', '')}"


class SeedFieldLengthTest(TestCase):
    maxDiff = None

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_superuser(
            email="seed-admin@example.com", password="x-Test-12345"
        )
        parent = CourseCategory.objects.create(name="Tech", slug="technology")
        for slug in ("web-development",):
            CourseCategory.objects.create(name=slug, slug=slug, parent=parent)

    def _run_all_seeds(self):
        failures = []
        for name in seed_command_names():
            # Seeds pop keys from their module-level COURSE dict, so reload
            # each module to make every run start from the file contents.
            sys.modules.pop(f"api.courses.management.commands.{name}", None)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    call_command(name, stdout=io.StringIO(), stderr=io.StringIO())
            except Exception as exc:  # noqa: BLE001 - report which seed broke
                failures.append((name, repr(exc)[:200]))
        return failures

    def test_every_seeded_string_fits_its_column(self):
        self._run_all_seeds()
        problems = []
        for model in CHECKED_MODELS:
            fields = [
                f
                for f in model._meta.concrete_fields
                if isinstance(f, (dj_models.CharField, dj_models.SlugField))
                and f.max_length
            ]
            for row in model.objects.all().iterator():
                for f in fields:
                    value = getattr(row, f.attname)
                    if isinstance(value, str) and len(value) > f.max_length:
                        problems.append(
                            f"{model.__name__}.{f.name} {_where(row)} "
                            f"len={len(value)} max={f.max_length}: {value[:60]!r}"
                        )
        self.assertEqual(problems, [], "\n".join(problems))

    def test_no_stray_llm_notes_in_arabic_fields(self):
        self._run_all_seeds()
        problems = []
        for model in CHECKED_MODELS:
            fields = [
                f
                for f in model._meta.concrete_fields
                if f.name.endswith("_ar")
                and isinstance(f, (dj_models.CharField, dj_models.TextField))
            ]
            for row in model.objects.all().iterator():
                for f in fields:
                    value = getattr(row, f.attname)
                    if isinstance(value, str) and STRAY_NOTE.search(value):
                        problems.append(
                            f"{model.__name__}.{f.name} {_where(row)}: {value[:80]!r}"
                        )
        self.assertEqual(problems, [], "\n".join(problems))

    def test_seed_commands_do_not_raise(self):
        # Card.save rejects LLM scaffolding in *_ar fields; a seed that hits
        # it stops half way.
        failures = self._run_all_seeds()
        self.assertEqual(failures, [], "\n".join(f"{n}: {e}" for n, e in failures))
