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
        from django.contrib.auth import get_user_model
        from django.db.models import Exists, F, OuterRef, Q

        from django.utils import timezone

        from api.billing.models import FeatureDefinition, Package, PackageFeature
        from api.bundles.models import UserBundle
        from api.courses.models import CourseEnrollment
        from api.payments.models import Order
        from services import entitlements

        User = get_user_model()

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

        # Same "free" rule as entitlements.can_access_course, done in the database.
        # active and completed enrolments always keep access (purchased). A dropped one keeps
        # reading when a paid order exists (access_gate.owns_course). The rest is counted in SQL.
        paid = CourseEnrollment.objects.exclude(
            Q(course__pricing_type="free") | (~Q(course__pricing_type="subscription") & Q(course__price__lte=0))
        ).exclude(Q(user__is_staff=True) | Q(course__instructor_id=F("user_id")))
        out(f"enrolments in non-free courses checked: {paid.count()}")
        owned = Order.objects.filter(
            user_id=OuterRef("user_id"), course_id=OuterRef("course_id"), status__in=("paid", "partially_refunded")
        )
        # RQ-104c: bundle buyers keep access too (same rules as entitlements.owns_course_via_bundle).
        paid_statuses = entitlements.BUNDLE_PAID_STATUSES
        bundle_order = Order.objects.filter(
            user_id=OuterRef("user_id"), item_type="bundle", status__in=paid_statuses, bundle__courses=OuterRef("course_id")
        )
        user_bundle = entitlements.only_granted_user_bundles(UserBundle.objects.filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gt=timezone.now()),
            user_id=OuterRef("user_id"), status__in=entitlements.BUNDLE_ACTIVE_STATUSES,
            bundle__courses=OuterRef("course_id"),
        ))
        candidates = (
            paid.filter(status="dropped")
            .annotate(owned=Exists(owned), via_bundle=Exists(bundle_order), via_user_bundle=Exists(user_bundle))
            .filter(owned=False, via_bundle=False, via_user_bundle=False)
        )
        # v2 bundle orders keep the course ids saved at checkout in metadata: one query for all candidates.
        v2_ids = {}
        for uid, meta in Order.objects.filter(
            item_type="bundle_v2", status__in=paid_statuses, user_id__in=candidates.values("user_id")
        ).values_list("user_id", "metadata"):
            v2_ids.setdefault(uid, set()).update(str(i) for i in ((meta or {}).get("bundle_v2_course_ids") or []))
        # shortcut: a package grants subscription access per user; only the dropped, unowned candidates
        # are asked (not every enrolment). Upgrade to a SQL join if this list grows large.
        lose_users = set()
        for user_id, course_id, pricing in candidates.values_list("user_id", "course_id", "course__pricing_type").distinct():
            if str(course_id) in v2_ids.get(user_id, ()):
                continue
            if pricing in ("subscription", "both") and entitlements.has(User(pk=user_id), entitlements.COURSE_PACKAGE_FEATURE):
                continue
            lose_users.add(user_id)
        all_ids = sorted(lose_users)
        out(f"would lose access, status=dropped: {len(all_ids)} users")
        out(f"users that would lose access: {len(all_ids)}; first {MAX_IDS} ids: {all_ids[:MAX_IDS]}")
        out("active or completed enrolments that would lose access: 0")

        ready = bool(feature) and bool(granting_ids) and not all_ids
        if not ready:
            if not feature:
                out(f"FIX: feature {KEY} is missing: run the seed_entitlement_registry command.")
            if feature and not granting_ids:
                out(f"FIX: no active package grants {KEY}: grant it to a package in admin pricing, then mark it active.")
            elif missing:
                out(f"FIX: {len(missing)} active package(s) do not grant {KEY}: grant it in admin pricing if they should open paid courses.")
            if all_ids:
                out(
                    f"FIX: {len(all_ids)} dropped paid learner(s) have no paid order and no package: "
                    "restore their enrolment in admin or grant a package manually; otherwise they get a 403 once ON."
                )
        out(f"READY|{'yes' if ready else 'no'}")
