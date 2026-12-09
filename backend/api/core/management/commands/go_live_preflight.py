"""P18-S2-T30: read-only go-live preflight. Prints PASS, FAIL or UNKNOWN per check.

Never writes, never calls a network service, never prints a value of any env var or secret.
UNKNOWN means the check can not be done from here (SES, AI vault reachability).

  manage.py go_live_preflight              all checks
  manage.py go_live_preflight --flag NAME  one launch flag (unknown name fails)
  manage.py go_live_preflight --scan       also run the static scan (T39)

Exit code 1 when any check is FAIL.
"""

import os
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor

from api.admin_ai.launch_state import build_launch_state
from api.core.launch_scan import scan_tree

# Names only. Values are never read into output.
ENV_NAMES = (
    "SECRET_KEY",
    "AI_CREDENTIALS_MASTER_KEY",
    "POSTGRES_DB",
    "POSTGRES_PASSWORD",
    "REDIS_URL",
    "AWS_COGNITO_USER_POOL_ID",
    "AWS_COGNITO_APP_CLIENT_ID",
)


class Command(BaseCommand):
    help = "Read-only go-live checks. PASS, FAIL or UNKNOWN per line. No secret values."

    def add_arguments(self, parser):
        parser.add_argument("--flag", help="Check one launch flag by name.")
        parser.add_argument("--scan", action="store_true", help="Also run the static scan.")

    def handle(self, *args, **opts):
        results = []
        if opts["flag"]:
            results.extend(self._flags(opts["flag"]))
        else:
            results.append(self._migrations())
            results.extend(self._flags(None))
            results.extend(self._env())
            results.append(("UNKNOWN", "ses", "not testable from here"))
            results.append(("UNKNOWN", "ai_vault_reachable", "not testable from here"))
            results.append(self._owner_actions())
        if opts["scan"]:
            results.append(self._scan())
        for status, name, note in results:
            self.stdout.write(f"{status} {name} {note}".rstrip())
        if any(r[0] == "FAIL" for r in results):
            raise CommandError("go_live_preflight: at least one check failed")

    def _migrations(self):
        try:
            ex = MigrationExecutor(connection)
            pending = ex.migration_plan(ex.loader.graph.leaf_nodes())
        except DatabaseError:
            return ("UNKNOWN", "migrations", "database not reachable")
        return ("FAIL", "migrations", f"{len(pending)} not applied") if pending else ("PASS", "migrations", "all applied")

    def _flags(self, only):
        rows = build_launch_state()["flags"]
        if only:
            rows = [r for r in rows if r["name"] == only]
            if not rows:
                return [("FAIL", only, "unknown flag name")]
        out = []
        for r in rows:
            note = f"now={r['state']} target={r['target']}"
            if not r["ok"] and r.get("owner_action"):
                note += f" blocked_by={r['owner_action']}"
            out.append(("PASS" if r["ok"] else "FAIL", r["name"], note))
        return out

    def _env(self):
        return [("PASS" if os.environ.get(n, "").strip() else "FAIL", f"env:{n}", "") for n in ENV_NAMES]

    def _owner_actions(self):
        path = Path(settings.BASE_DIR).parent / "docs" / "OWNER_ACTIONS.md"
        if not path.exists():
            return ("UNKNOWN", "owner_actions_open", "docs/OWNER_ACTIONS.md not found")
        # shortcut: the file has no done column, so every summary row counts as open.
        n = len(re.findall(r"(?m)^\| OA-\d+ \|", path.read_text(encoding="utf-8")))
        return ("PASS" if n == 0 else "FAIL", "owner_actions_open", str(n))

    def _scan(self):
        found = scan_tree(Path(settings.BASE_DIR))
        if not found:
            return ("PASS", "static_scan", "no findings")
        for rule, rel, line in found[:50]:
            self.stdout.write(f"FAIL static_scan:{rule} {rel}:{line}")
        return ("FAIL", "static_scan", f"{len(found)} findings")
