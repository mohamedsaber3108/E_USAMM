"""Check that every registered feature is wired: flag, API URL, nav link, admin page, package key.

Reads api/core/feature_registry.py. Prints one line per feature and a SUMMARY line.
Never prints a setting value other than on, off or unset.
Exit code 1 when any feature FAILs, or when --strict is set and any feature WARNs.
"""
import json
import os
import sys
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import DatabaseError
from django.urls import Resolver404, resolve

from api.core import feature_registry

NAV_FILES = ("src/components/Navbar.tsx", "src/admin/design/navConfig.ts")
ADMIN_NAV_FILE = "src/admin/design/navConfig.ts"
_TRUE = ("1", "true", "yes", "on")
_FALSE = ("0", "false", "no", "off", "")


def flag_state(name):
    """Return 'on', 'off' or 'unset'. A flag is a settings attribute, else an env var."""
    value = getattr(settings, name, None)
    if value is None:
        value = os.getenv(name)
    if value is None:
        return "unset"
    if isinstance(value, bool):
        return "on" if value else "off"
    text = str(value).strip().lower()
    if text in _TRUE:
        return "on"
    return "off" if text in _FALSE else "on"


def _read(frontend_dir, rel):
    try:
        return (Path(frontend_dir) / rel).read_text(encoding="utf-8")
    except OSError:
        return None


def _in_text(text, path):
    return any(f"{q}{path}{q}" in text for q in ("'", '"', "`"))


class Command(BaseCommand):
    help = "Check flag, URL, nav link, admin page and package key for every registered feature."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true", help="Count WARN as FAIL and exit 1 on any WARN.")
        parser.add_argument("--json", action="store_true", help="Print machine-readable JSON only.")
        parser.add_argument("--frontend-dir", default=None, help="Path of the frontend folder.")
        parser.add_argument("--skip-frontend", action="store_true", help="Do not check nav links (no frontend source on this host).")

    def handle(self, *args, **options):
        frontend_dir = options["frontend_dir"] or str(Path(settings.BASE_DIR).parent / "frontend")
        nav_texts, admin_text, frontend_note = self._load_frontend(frontend_dir, options["skip_frontend"])
        package_keys = self._package_keys()

        results = []
        if frontend_note:
            results.append({"name": "frontend_source", "status": "WARN", "detail": frontend_note})
        for feature in feature_registry.REGISTRY:
            results.append(self._check(feature, nav_texts, admin_text, package_keys))

        counts = {s: sum(1 for r in results if r["status"] == s) for s in ("PASS", "WARN", "FAIL")}
        strict = options["strict"]
        bad = counts["FAIL"] + (counts["WARN"] if strict else 0)

        if options["json"]:
            self.stdout.write(json.dumps({
                "results": results,
                "summary": {"pass": counts["PASS"], "warn": counts["WARN"], "fail": counts["FAIL"], "strict": strict},
            }))
        else:
            for r in results:
                self.stdout.write(f"{r['status']} {r['name']}: {r['detail']}")
            self.stdout.write(
                f"SUMMARY|audit_feature_wiring pass={counts['PASS']} warn={counts['WARN']} fail={counts['FAIL']}"
            )
        if bad:
            sys.exit(1)

    def _load_frontend(self, frontend_dir, skip):
        """Return (nav_text, admin_nav_text, note). Text is None when the check is skipped."""
        if skip:
            return None, None, None
        texts = [_read(frontend_dir, rel) for rel in NAV_FILES]
        if all(t is None for t in texts):
            return None, None, "frontend source not found, nav checks skipped (use --skip-frontend on a server without it)"
        nav = "\n".join(t for t in texts if t)
        return nav, texts[1], None

    def _package_keys(self):
        """Set of FeatureDefinition keys, or None when the billing table is not readable."""
        try:
            from api.billing.models import FeatureDefinition

            return set(FeatureDefinition.objects.values_list("key", flat=True))
        except DatabaseError:
            return None

    def _check(self, feature, nav_text, admin_text, package_keys):
        notes, problems = [], []

        if feature.flag:
            notes.append(f"flag {feature.flag}={flag_state(feature.flag)}")
        if feature.url:
            try:
                resolve(feature.url)
                notes.append("url ok")
            except Resolver404:
                problems.append(f"url {feature.url} does not resolve")
        if feature.nav and nav_text is not None:
            if _in_text(nav_text, feature.nav):
                notes.append("nav ok")
            else:
                problems.append(f"nav {feature.nav} not in Navbar.tsx or navConfig.ts")
        if feature.admin_page and admin_text is not None:
            if _in_text(admin_text, feature.admin_page):
                notes.append("admin page ok")
            else:
                problems.append(f"admin page {feature.admin_page} not in navConfig.ts")
        if feature.optional and not feature.url:
            problems.append("no API path declared yet")
        if feature.package_key:
            if package_keys is None:
                problems.append("package keys unreadable (billing table missing)")
            elif feature.package_key in package_keys:
                notes.append(f"package {feature.package_key} ok")
            else:
                problems.append(f"package key {feature.package_key} not in FeatureDefinition (run manage.py seed_entitlement_registry)")

        if problems:
            status = "WARN" if feature.optional else "FAIL"
            detail = "; ".join(problems) + (" (optional, open PR)" if feature.optional else "")
        else:
            status = "PASS"
            detail = "; ".join(notes) or "nothing to check"
        return {"name": feature.name, "status": status, "detail": detail}
