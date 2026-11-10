"""
Assign the approved EGP price points to the existing course catalog.

    python manage.py apply_course_price_tiers                 # DRY RUN (default): shows the plan, writes nothing
    python manage.py apply_course_price_tiers --apply         # backs up, then writes
    python manage.py apply_course_price_tiers --apply --only-invalid
    python manage.py apply_course_price_tiers --rollback backups/course_prices_<ts>.json

Safety properties
  * default is a DRY RUN; nothing is written without --apply
  * before writing, a JSON snapshot of every course's pricing fields is saved
    (path printed) and can be restored with --rollback
  * all-or-nothing transaction; every change is validated against the pricing
    rules and written to the AdminAuditLog
  * only pricing_type / price / currency are touched — course content,
    enrollments, orders and transactions are NOT modified
  * free courses stay free unless --include-free is passed (a business decision)
  * price caches are invalidated afterwards
"""

import json
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from api.courses.models import Course
from api.courses.pricing_ops import apply_price_map, restore_pricing_snapshot
from api.courses.pricing_tiers import distribution, plan_course_prices
from api.payments.pricing import PricingError, approved_price_points


class Command(BaseCommand):
    help = "Assign approved EGP price points to all courses (dry-run by default)."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Write the plan (default is dry-run).")
        parser.add_argument("--only-invalid", action="store_true",
                            help="Keep courses whose price is already valid; fix only invalid/missing ones.")
        parser.add_argument("--include-free", action="store_true",
                            help="ALSO price free courses (default: free courses stay free).")
        parser.add_argument("--backup-dir", default="backups",
                            help="Directory for the pre-change snapshot (default: ./backups).")
        parser.add_argument("--rollback", metavar="FILE", help="Restore pricing from a snapshot file and exit.")

    # ── rollback ────────────────────────────────────────────────────────────
    def _rollback(self, path: str):
        p = Path(path)
        if not p.is_file():
            raise CommandError(f"Snapshot not found: {p}")
        data = json.loads(p.read_text(encoding="utf-8"))
        restored = restore_pricing_snapshot(data["courses"], source=f"rollback:{p.name}")
        self.stdout.write(self.style.SUCCESS(f"Restored {restored} course(s) from {p}"))

    # ── main ────────────────────────────────────────────────────────────────
    def handle(self, *args, **opts):
        if opts["rollback"]:
            return self._rollback(opts["rollback"])

        courses = list(Course.objects.select_related("category", "category__parent", "category__domain").order_by("id"))
        plan = plan_course_prices(courses, only_invalid=opts["only_invalid"], include_free=opts["include_free"])
        updates = [r for r in plan if r.action == "update"]

        self.stdout.write(f"Courses audited : {len(plan)}")
        self.stdout.write(f"To update       : {len(updates)}")
        self.stdout.write(f"Unchanged/skip  : {len(plan) - len(updates)}")
        self.stdout.write("Resulting distribution (paid courses):")
        dist = distribution(plan)
        for price in approved_price_points():
            self.stdout.write(f"  {price:>4} EGP : {dist[price]}")
        self.stdout.write("")
        for r in plan:
            marker = "->" if r.action == "update" else "  "
            self.stdout.write(
                f"  #{r.course_id:<4} {r.slug[:44]:<44} [{r.category[:18]:<18}] "
                f"{r.current_type:<8} {str(r.current_price):>8} {marker} {r.target_type:<8} {r.target_price:>4}"
                f"  ({r.note})"
            )

        if not opts["apply"]:
            self.stdout.write(self.style.WARNING("\nDRY RUN — nothing was written. Re-run with --apply to commit."))
            return

        # 1) snapshot
        backup_dir = Path(opts["backup_dir"])
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        snapshot = backup_dir / f"course_prices_{stamp}.json"
        snapshot.write_text(json.dumps({
            "created_at": stamp,
            "courses": [
                {"id": c.pk, "slug": c.slug, "pricing_type": c.pricing_type,
                 "price": str(c.price), "currency": c.currency}
                for c in courses
            ],
        }, indent=2), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"\nSnapshot saved: {snapshot}"))

        # 2) apply (validated, atomic, audited)
        targets = {r.course_id: (r.target_type, r.target_price) for r in updates}
        try:
            results = apply_price_map(targets, source="apply_course_price_tiers")
        except PricingError as exc:
            raise CommandError(f"Aborted, nothing was written: {exc.message}")
        changed = sum(1 for r in results if r["changed"])
        self.stdout.write(self.style.SUCCESS(f"Updated {changed} course(s)."))
        self.stdout.write(f"Rollback with: python manage.py apply_course_price_tiers --rollback {snapshot}")
