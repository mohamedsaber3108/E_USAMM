"""RQ-104b: read-only check before turning flag entitlements.course_access ON. Writes nothing.

Prints: packages that do not grant courses.paid_access, enrolments in non-free courses whose user
would lose access (the same can_access_course the views call), and a final READY line.
"""

from django.core.management.base import BaseCommand

KEY = "courses.paid_access"
MAX_IDS = 20


class Command(BaseCommand):
    help = "Read-only: is it safe to turn entitlements.course_access ON? Prints READY|yes or READY|no."

    def handle(self, *args, **options):
        from api.billing.models import FeatureDefinition, Package, PackageFeature
        from api.courses.models import CourseEnrollment
        from services import entitlements

        out = self.stdout.write
        feature = FeatureDefinition.objects.filter(key=KEY).first()
        out(f"feature {KEY}: {'present' if feature else 'MISSING (run seed_entitlement_registry)'}")

        active = list(Package.objects.filter(status="active").order_by("code", "version"))
        granting_ids = set()
        if feature:
            granting_ids = {
                pf.package_id
                for pf in PackageFeature.objects.filter(feature=feature, package__status="active")
                if pf.value in (True, 1, "true", "True")
            }
        missing = [p for p in active if p.id not in granting_ids]
        out(f"active packages: {len(active)}; granting {KEY}: {len(granting_ids)}; not granting: {len(missing)}")
        for p in missing:
            out(f"  not granting: {p.code} v{p.version} kind={p.kind}")

        # Same rule as entitlements.can_access_course for "free"; everything else goes through the real function.
        paid = CourseEnrollment.objects.exclude(course__pricing_type="free").select_related("user", "course")
        lose = {}
        total = 0
        for e in paid.iterator(chunk_size=500):
            if e.user.is_staff or e.course.instructor_id == e.user_id:
                continue
            total += 1
            if not entitlements.can_access_course(e.user, e.course).allowed:
                lose.setdefault(e.status, set()).add(e.user_id)
        out(f"enrolments in non-free courses checked: {total}")
        all_ids = sorted(set().union(*lose.values())) if lose else []
        for status_name, ids in sorted(lose.items()):
            out(f"would lose access, status={status_name}: {len(ids)} users")
        out(f"users that would lose access: {len(all_ids)}; first {MAX_IDS} ids: {all_ids[:MAX_IDS]}")
        active_losers = len(lose.get("active", ())) + len(lose.get("completed", ()))
        out(f"active or completed enrolments that would lose access: {active_losers}")

        ready = bool(feature) and bool(granting_ids) and not all_ids
        out(f"READY|{'yes' if ready else 'no'}")
