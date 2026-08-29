"""
Seed TranslationGlossary with bilingual terms from the UNESCO Thesaurus.

Data source: UNESCO Thesaurus SPARQL endpoint (or bundled fixture)
License: CC BY-SA 3.0 IGO (recorded per entry in source_license)
"""

import json
import logging
import os
import time
import urllib.parse
import urllib.request

from django.core.management.base import BaseCommand

from api.translation.models import TranslationGlossary

logger = logging.getLogger(__name__)

SPARQL_ENDPOINT = "https://vocabularies.unesco.org/sparql"
SOURCE_LICENSE = "CC BY-SA 3.0 IGO"
BATCH_SIZE = 250
TARGET_TERMS = 250

FIXTURE_PATH = os.path.join(
    os.path.dirname(__file__), os.pardir, os.pardir,
    "fixtures", "unesco_thesaurus_terms.json",
)

SPARQL_QUERY_TEMPLATE = """
SELECT ?concept ?labelEn ?labelAr WHERE {{
  ?concept a <http://www.w3.org/2004/02/skos/core#Concept> .
  ?concept <http://www.w3.org/2004/02/skos/core#prefLabel> ?labelEn .
  FILTER(LANG(?labelEn) = 'en')
  ?concept <http://www.w3.org/2004/02/skos/core#prefLabel> ?labelAr .
  FILTER(LANG(?labelAr) = 'ar')
}}
ORDER BY ?labelEn
LIMIT {limit} OFFSET {offset}
"""


def _fetch_sparql(query: str) -> list[dict]:
    data = urllib.parse.urlencode({"query": query}).encode("utf-8")
    req = urllib.request.Request(
        SPARQL_ENDPOINT,
        data=data,
        headers={"Accept": "application/sparql-results+json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["results"]["bindings"]


def _load_fixture() -> list[dict]:
    path = os.path.normpath(FIXTURE_PATH)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Command(BaseCommand):
    help = "Seed 200+ bilingual terms from the UNESCO Thesaurus (CC BY-SA 3.0 IGO)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--target",
            type=int,
            default=TARGET_TERMS,
            help="Minimum number of terms to seed (default: 250)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print terms without saving to database",
        )
        parser.add_argument(
            "--live",
            action="store_true",
            help="Fetch from SPARQL API instead of bundled fixture",
        )

    def handle(self, *args, **options):
        target = options["target"]
        dry_run = options["dry_run"]
        use_live = options["live"]

        if use_live:
            self._seed_from_api(target, dry_run)
        else:
            self._seed_from_fixture(target, dry_run)

    def _seed_from_fixture(self, target, dry_run):
        self.stdout.write("Loading terms from bundled UNESCO Thesaurus fixture...")
        try:
            terms = _load_fixture()
        except FileNotFoundError:
            self.stderr.write(
                self.style.ERROR(
                    "Fixture file not found. Run with --live to fetch from API, "
                    "or ensure api/translation/fixtures/unesco_thesaurus_terms.json exists."
                )
            )
            return

        created = 0
        updated = 0
        for entry in terms[:target]:
            term_en = entry["term_en"]
            term_ar = entry["term_ar"]
            source_uri = entry["source_uri"]

            if dry_run:
                self.stdout.write(f"  {term_en} -> {term_ar}  [{source_uri}]")
                created += 1
                continue

            _, was_created = TranslationGlossary.objects.update_or_create(
                term_en=term_en,
                defaults={
                    "term_ar": term_ar,
                    "source_uri": source_uri,
                    "source_license": SOURCE_LICENSE,
                    "authority_tier": "official",
                    "context": "education",
                },
            )
            if was_created:
                created += 1
            else:
                updated += 1

        self._report(created, updated, dry_run)

    def _seed_from_api(self, target, dry_run):
        created = 0
        updated = 0
        offset = 0

        self.stdout.write(
            f"Fetching bilingual terms from UNESCO Thesaurus SPARQL API (target: {target})..."
        )

        while (created + updated) < target:
            query = SPARQL_QUERY_TEMPLATE.format(limit=BATCH_SIZE, offset=offset)
            try:
                bindings = _fetch_sparql(query)
            except Exception as exc:
                self.stderr.write(f"SPARQL request failed at offset {offset}: {exc}")
                break

            if not bindings:
                self.stdout.write(
                    f"No more results at offset {offset} — UNESCO Thesaurus exhausted."
                )
                break

            for row in bindings:
                term_en = row["labelEn"]["value"].strip()
                term_ar = row["labelAr"]["value"].strip()
                concept_uri = row["concept"]["value"]

                if not term_en or not term_ar:
                    continue
                if len(term_en) > 200 or len(term_ar) > 200:
                    continue

                if dry_run:
                    self.stdout.write(f"  {term_en} -> {term_ar}  [{concept_uri}]")
                    created += 1
                    continue

                _, was_created = TranslationGlossary.objects.update_or_create(
                    term_en=term_en,
                    defaults={
                        "term_ar": term_ar,
                        "source_uri": concept_uri,
                        "source_license": SOURCE_LICENSE,
                        "authority_tier": "official",
                        "context": "education",
                    },
                )
                if was_created:
                    created += 1
                else:
                    updated += 1

            offset += BATCH_SIZE
            self.stdout.write(
                f"  Batch done — offset {offset}, "
                f"created {created}, updated {updated}"
            )
            time.sleep(0.5)

        self._report(created, updated, dry_run)

    def _report(self, created, updated, dry_run):
        total = created + updated
        action = "Would seed" if dry_run else "Seeded"
        self.stdout.write(
            self.style.SUCCESS(
                f"{action} {total} terms ({created} new, {updated} updated) "
                f"from UNESCO Thesaurus."
            )
        )
        if total < 200 and not dry_run:
            self.stderr.write(
                self.style.WARNING(
                    f"Only {total} terms seeded — below the 200-term minimum. "
                    f"Check fixture file or API connectivity."
                )
            )
