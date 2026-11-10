"""
Read-only audit of EVERY course's pricing against the pricing rules.

    python manage.py audit_course_prices
    python manage.py audit_course_prices --json
    python manage.py audit_course_prices --fail-on-invalid      # exit 1 if any invalid

Never writes. Safe to run on production at any time. Reports:
  * total courses, by pricing type and by status
  * distribution across the approved price points
  * every course violating a rule (missing / below minimum / above maximum /
    not an approved point / decimal / non-EGP currency / free-with-price /
    legacy 'paid' type), with the reason
"""

import json

from django.core.management.base import BaseCommand

from api.courses.pricing_ops import audit_catalog


class Command(BaseCommand):
    help = "Read-only audit of all course prices against the pricing rules."

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
        parser.add_argument("--fail-on-invalid", action="store_true",
                            help="Exit with status 1 when any course violates a pricing rule.")

    def handle(self, *args, **opts):
        report = audit_catalog()
        if opts["json"]:
            self.stdout.write(json.dumps(report, indent=2, default=str))
        else:
            self.stdout.write(f"Total courses audited : {report['total']}")
            self.stdout.write(f"  free                : {report['free']}")
            self.stdout.write(f"  paid, valid         : {report['paid_valid']}")
            self.stdout.write(f"  INVALID             : {report['invalid_count']}")
            self.stdout.write(f"By pricing type       : {report['by_pricing_type']}")
            self.stdout.write(f"By status             : {report['by_status']}")
            self.stdout.write("Distribution (EGP -> courses):")
            for price, count in report["distribution"].items():
                self.stdout.write(f"  {price:>4} EGP : {count}")
            if report["invalid"]:
                self.stdout.write("Courses violating pricing rules:")
                for row in report["invalid"]:
                    codes = ", ".join(i["code"] for i in row["issues"])
                    self.stdout.write(
                        f"  #{row['id']} {row['slug']} [{row['pricing_type']} {row['price']} {row['currency']}] -> {codes}"
                    )
        if opts["fail_on_invalid"] and report["invalid_count"]:
            raise SystemExit(1)
