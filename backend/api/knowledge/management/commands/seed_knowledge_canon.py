"""Seed the P16 knowledge canon (api/knowledge/canon/kb_canon.json).

Safe to run many times:
- Match an existing source by isbn_doi, then url, then title (case-insensitive).
- A new source is created as metadata_only, internal and unreviewed.
- An existing source only gets its EMPTY fields filled. Admin edits are kept.
- allowed_use, visibility and the review fields are never touched on existing rows.
- Nothing is ever deleted.
--dry-run reports what would happen and writes nothing.

shortcut: no refresh_policy, so it is not stored; add a field in a later slice.
Arabic titles and the Domain/QualityStandard fill (task 7) are not done here.
"""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.knowledge.models import (
    ALLOWED_USE_METADATA_ONLY,
    AUTHORITY_TIER_CHOICES,
    RECENCY_DECAY_CHOICES,
    KnowledgeSource,
)

CANON_PATH = Path(__file__).resolve().parents[2] / "canon" / "kb_canon.json"

# Fields a canon row may fill on an existing source when it is empty.
FILL_FIELDS = [
    "authors", "publisher", "isbn_doi", "url", "license", "license_url",
    "rights_note", "vendor", "authority_tier", "recency_decay_domain",
    "key_topics",
]
# Set only when the row is created (their defaults are not "empty").
CREATE_ONLY_FIELDS = ["source_type", "credibility", "language"]

SOURCE_TYPES = {k for k, _ in KnowledgeSource.SOURCE_TYPES}
TIERS = {k for k, _ in AUTHORITY_TIER_CHOICES}
DECAYS = {k for k, _ in RECENCY_DECAY_CHOICES}
TITLE_MAX = 300


def load_canon(path=CANON_PATH):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CommandError(f"Cannot read canon file {path}: {exc}")
    rows = data.get("sources") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise CommandError("Canon file has no sources list.")
    for i, row in enumerate(rows):
        _validate(i, row)
    return data


def _validate(i, row):
    where = f"sources[{i}]"
    if not isinstance(row, dict) or not str(row.get("title", "")).strip():
        raise CommandError(f"{where}: title is required")
    if len(row["title"]) > TITLE_MAX:
        raise CommandError(f"{where}: title is too long")
    if row.get("source_type", "article") not in SOURCE_TYPES:
        raise CommandError(f"{where}: bad source_type")
    if row.get("authority_tier", "") not in TIERS | {""}:
        raise CommandError(f"{where}: bad authority_tier")
    if row.get("recency_decay_domain", "") not in DECAYS | {""}:
        raise CommandError(f"{where}: bad recency_decay_domain")
    cred = row.get("credibility", 2)
    if not isinstance(cred, int) or isinstance(cred, bool) or not 1 <= cred <= 5:
        raise CommandError(f"{where}: credibility must be 1 to 5")
    if not isinstance(row.get("key_topics", []), list):
        raise CommandError(f"{where}: key_topics must be a list")


def find_existing(row):
    """isbn_doi first, then url, then title. Oldest row wins."""
    for field in ("isbn_doi", "url"):
        value = (row.get(field) or "").strip()
        if value:
            hit = KnowledgeSource.objects.filter(**{field: value}).order_by("id").first()
            if hit:
                return hit
    return KnowledgeSource.objects.filter(title__iexact=row["title"].strip()).order_by("id").first()


def _values(row, default_note):
    vals = {f: row.get(f, "") for f in FILL_FIELDS if f != "key_topics"}
    topics = list(row.get("key_topics", []))
    for tag in (f"canon:{row['domain']}" if row.get("domain") else "",
                f"locale:{row['locale']}" if row.get("locale") else ""):
        if tag and tag not in topics:
            topics.append(tag)
    vals["key_topics"] = topics
    if not vals["rights_note"]:
        vals["rights_note"] = default_note
    return vals


def seed(data, dry_run=False):
    """Returns counts. Writes only when dry_run is False."""
    note = data.get("default_rights_note", "")
    counts = {"created": 0, "filled": 0, "unchanged": 0, "fields_filled": 0}
    for row in data["sources"]:
        vals = _values(row, note)
        existing = find_existing(row)
        if existing is None:
            counts["created"] += 1
            if not dry_run:
                KnowledgeSource.objects.create(
                    title=row["title"].strip(),
                    title_ar=row.get("title_ar", ""),
                    allowed_use=ALLOWED_USE_METADATA_ONLY,
                    visibility="internal",
                    **{f: row[f] for f in CREATE_ONLY_FIELDS if f in row},
                    **vals,
                )
            continue
        changed = [f for f, v in vals.items() if v and not getattr(existing, f)]
        if not changed:
            counts["unchanged"] += 1
            continue
        counts["filled"] += 1
        counts["fields_filled"] += len(changed)
        if not dry_run:
            for f in changed:
                setattr(existing, f, vals[f])
            existing.save(update_fields=changed + ["updated_at"])
    return counts


class Command(BaseCommand):
    help = "Seed the knowledge canon as metadata_only sources. Fills empty fields only."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Report only, write nothing.")
        parser.add_argument("--file", default=str(CANON_PATH), help="Canon JSON file.")

    def handle(self, *args, **opts):
        data = load_canon(opts["file"])
        dry = opts["dry_run"]
        with transaction.atomic():
            counts = seed(data, dry_run=dry)
        label = "DRY RUN (nothing written)" if dry else "Done"
        self.stdout.write(
            f"{label}: created={counts['created']} filled={counts['filled']} "
            f"unchanged={counts['unchanged']} fields_filled={counts['fields_filled']}"
        )
