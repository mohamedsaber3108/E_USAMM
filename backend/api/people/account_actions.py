"""P24-A1-T6: import actions on people who already have an account.

enrol, tag, segment and grant run the same function as the matching bulk action in
users.bulk (_do_enrol, _do_tag_add, _do_grant). package runs the billing grant function
(billing.views_admin.create_package_grant), the one place a staff package grant is made. So
access is only ever given through the existing paths, and each path keeps its own rules:
grant is for a super admin, package needs the catalogue permission pricing.override.grant.

None of these actions sends an email. Bundle enrolment is not here: it waits for PR 405
(UserBundle.granted_by), which a staff bundle grant must set.

shortcut: "segment" adds the people to a segment of kind "tag" (a list people are added to).
Other segments are rules that fill themselves, so nobody can be added to them.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Q

PACKAGE_PERMISSION = "pricing.override.grant"
PACKAGE_MAX_DAYS = 365
AUDIT_REASON_MAX = 255

# import action -> (bulk action or None, outcome)
ACTION_MAP = {
    "enrol": ("enrol", "enrolled"),
    "tag": ("tag_add", "tagged"),
    "segment": ("tag_add", "tagged"),
    "grant": ("grant", "granted"),
    "package": (None, "package_granted"),
}
ACTIONS = tuple(ACTION_MAP)
OUTCOMES = frozenset(o for _a, o in ACTION_MAP.values())


class ParamsRefused(Exception):
    """The staff member sent bad action settings. ``status`` is the HTTP code, ``code`` a stable
    name the screen turns into a message in the staff member's language."""

    def __init__(self, message, status=400, code="bad_settings"):
        super().__init__(message)
        self.status, self.code = status, code


def has_package_permission(user):
    from api.core.permission_catalogue import has_catalogue_permission

    return has_catalogue_permission(user, PACKAGE_PERMISSION)


def existing_user_ids(batch):
    return {r.existing.get("id") for r in batch.rows.filter(status="existing")
            if (r.existing or {}).get("kind") == "user"}


def _reason(reason, limit=300):
    from api.users import bulk

    try:
        text = bulk.clean_reason(reason)
    except bulk.BulkRefused as exc:
        raise ParamsRefused(str(exc), 400, "reason_required") from exc
    if len(text) > limit:
        raise ParamsRefused(f"A reason of 3 to {limit} characters is required.", 400, "reason_required")
    return text


# ------------------------------------------------------------------ settings

def clean_params(actor, action, params, reason):
    if action not in ACTION_MAP:
        return {}
    from api.users import bulk

    params = params if isinstance(params, dict) else {}
    try:
        if action == "package":
            return _clean_package(actor, params, reason)
        if action == "segment":
            return _clean_segment(params)
        bulk_action = ACTION_MAP[action][0]
        bulk._check_who(actor, bulk_action)  # grant: super admin only, as in bulk
        clean = bulk.clean_params(bulk_action, params)
        if action == "enrol":
            bulk._course(clean)
        elif action == "tag":
            bulk._tag(clean)
    except bulk.BulkRefused as exc:
        code = {403: "forbidden", 404: "option_not_found"}.get(exc.status, "bad_settings")
        raise ParamsRefused(str(exc), exc.status, code) from exc
    if action == "grant":
        clean["reason"] = _reason(reason)
    return clean


def _clean_segment(params):
    from api.analytics.models import Segment
    from api.users import bulk

    segment_id = bulk._int(params, "segment_id")
    segment = Segment.objects.filter(pk=segment_id).first()
    if segment is None:
        raise ParamsRefused("Segment not found.", 404, "option_not_found")
    definition = segment.definition or {}
    tag_id = definition.get("tag_id")
    if definition.get("kind") != "tag" or isinstance(tag_id, bool) or not isinstance(tag_id, int):
        raise ParamsRefused("Only a segment that is a tag list takes members.", 400, "segment_not_a_list")
    bulk._tag({"tag_id": tag_id})
    return {"segment_id": segment_id, "tag_id": tag_id}


def _clean_package(actor, params, reason):
    from api.billing.models import Package

    if not has_package_permission(actor):
        raise ParamsRefused("You need the package grant permission.", 403, "forbidden")
    code, days = params.get("package_code"), params.get("days")
    if not isinstance(code, str) or not 0 < len(code) <= 80:
        raise ParamsRefused("Pick a package.", 400, "bad_settings")
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= PACKAGE_MAX_DAYS:
        raise ParamsRefused(f"days must be 1 to {PACKAGE_MAX_DAYS}.", 400, "bad_settings")
    if not Package.objects.filter(code=code, status="active").exists():
        raise ParamsRefused("Package not found.", 404, "option_not_found")
    return {"package_code": code, "days": days, "reason": _reason(reason, AUDIT_REASON_MAX)}


# ------------------------------------------------------------------ job

def prepare(batch, ctx):
    """One query for every account of the batch (instead of one per row). Done once per job run."""
    if ctx["action"] not in ACTION_MAP:
        return
    # shortcut: the list is read when the job starts; an account switched off while the job runs
    # is still processed. The job takes seconds to minutes; add a per-row check if that matters.
    ctx["users"] = {u.pk: u for u in get_user_model().objects.filter(pk__in=existing_user_ids(batch), is_active=True)}


def apply(batch, row, ctx):
    from api.users import bulk

    if row.status == "duplicate":
        return "skipped_duplicate", ""
    if row.status == "new" or (row.existing or {}).get("kind") == "contact":
        return "skipped_no_account", ""
    if row.status != "existing":
        return "error", (row.reasons or ["invalid"])[0][:40]
    action = ctx["action"]
    bulk_action, outcome = ACTION_MAP[action]
    # The person who pressed commit, not the creator of the list: their rights, their own account, their audit.
    actor, params = batch.committer or batch.actor, (batch.target or {}).get("params") or {}
    # The staff member may have lost the right between the preview and the job.
    if (action == "grant" and not actor.is_superuser) or (action == "package" and not has_package_permission(actor)):
        return "error", "not_allowed"
    uid = row.existing.get("id")
    users = ctx.get("users")
    user = users.get(uid) if users is not None else get_user_model().objects.filter(pk=uid, is_active=True).first()
    if user is None:
        return "error", "no_active_user"
    row.user = user
    if action == "package":
        return _apply_package(batch, row, user, actor, params, ctx["now"])
    skipped = {}
    if action == "grant":
        from api.admin_ai.models import FeatureGrant

        grants_before = set(FeatureGrant.objects.filter(user=user, key=params["key"]).values_list("pk", flat=True))
    try:
        affected, extra = getattr(bulk, "_do_" + bulk_action)(actor, {user.pk: user}, skipped, params, ctx["now"])
    except bulk.BulkRefused:
        return "error", "refused"
    if not affected:
        return ("skipped_not_allowed" if skipped.get("not_allowed") or skipped.get("inactive")
                else "skipped_existing"), ""
    if action == "grant":
        # The grant this row made is the one that was not there before (a grant made by hand, before
        # or after, is never recorded here, so undo never touches it).
        made = set(FeatureGrant.objects.filter(user=user, key=params["key"]).values_list("pk", flat=True)) - grants_before
        row.result = {"grant_id": made.pop()} if len(made) == 1 else {}
    if action == "segment":
        extra = {**extra, "segment_id": params["segment_id"]}
    bulk._audit_each(actor, bulk_action, affected, params.get("reason"), None, None,
                     import_batch_id=batch.pk, **extra)
    return outcome, ""


def _held_package(user_ids, code, now):
    from api.billing.models import UserPackage

    return UserPackage.objects.filter(
        user_id__in=user_ids, package__code=code, status__in=("active", "grace"), starts_at__lte=now,
    ).filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))


def _apply_package(batch, row, user, actor, params, now):
    from api.billing.models import Package
    from api.billing.views_admin import create_package_grant

    code = params["package_code"]
    if _held_package([user.pk], code, now).exists():
        return "skipped_existing", ""
    pkg = Package.objects.filter(code=code, status="active").order_by("-version").first()
    if pkg is None:
        return "error", "package_gone"
    grant = create_package_grant(
        actor, user, pkg, starts_at=now, ends_at=now + timedelta(days=params["days"]), reason=params["reason"],
        source_id=f"import:{batch.pk}:{user.pk}", extra={"import_batch_id": batch.pk},
    )
    row.result = {"user_package_id": grant.pk}
    return "package_granted", ""


# ------------------------------------------------------------------ undo

def undo(batch, row, ctx):
    from api.core.audit import record

    params = (batch.target or {}).get("params") or {}
    uid, actor = row.user_id, ctx.get("actor") or batch.actor
    if uid is None:
        return "undone"
    if row.outcome == "enrolled":
        from api.courses.models import CourseEnrollment

        e = CourseEnrollment.objects.select_for_update().filter(user_id=uid, course_id=params.get("course_id")).first()
        if e is None:
            return "undone"
        # A person who was enrolled before, or has started, keeps the enrolment.
        if (e.enrolled_at < batch.created_at or e.status != "active" or e.progress_percentage
                or e.cards_revealed or e.points_earned):
            return "kept_in_use"
        e.delete()
    elif row.outcome == "tagged":
        from api.users.models import UserTagLink

        UserTagLink.objects.filter(user_id=uid, tag_id=params.get("tag_id")).delete()
    elif row.outcome == "granted":
        from api.admin_ai.models import FeatureGrant

        grant_id = (row.result or {}).get("grant_id")
        if grant_id is None:
            raise RuntimeError("no stored grant id")  # counted as undo_failed; a second undo retries
        done = FeatureGrant.objects.filter(pk=grant_id, user_id=uid, revoked_at__isnull=True).update(
            revoked_at=ctx["now"], revoked_by=actor)
        if done:
            record(actor, "import_grant_revoked", "User", object_id=uid,
                   changes={"grant_id": grant_id, "key": params.get("key"), "import_batch_id": batch.pk})
    else:  # package_granted
        from api.billing.models import UserPackage
        from api.billing.views_admin import cancel_package_grant

        grant_id = (row.result or {}).get("user_package_id")
        if grant_id is None:
            raise RuntimeError("no stored package grant id")
        grant = UserPackage.objects.select_for_update().filter(pk=grant_id, user_id=uid).first()
        if grant is not None and grant.status in ("active", "grace"):
            cancel_package_grant(actor, grant, reason=f"Import {batch.pk} undone",
                                 extra={"import_batch_id": batch.pk})
    return "undone"


# ------------------------------------------------------------------ dry run

def dry_run(batch, action, params):
    """Read-only: what the job would do for each kind of row."""
    from django.utils import timezone

    now = timezone.now()
    rows = list(batch.rows.all())
    ids = existing_user_ids(batch)
    active = set(get_user_model().objects.filter(pk__in=ids, is_active=True).values_list("pk", flat=True))
    have, reactivate = set(), set()
    if action == "enrol":
        from api.courses.models import CourseEnrollment

        for uid, status in CourseEnrollment.objects.filter(
                course_id=params["course_id"], user_id__in=active).values_list("user_id", "status"):
            (reactivate if status == "dropped" else have).add(uid)
    elif action in ("tag", "segment"):
        from api.users.models import UserTagLink

        have = set(UserTagLink.objects.filter(tag_id=params["tag_id"], user_id__in=active)
                   .values_list("user_id", flat=True))
    elif action == "grant":
        from api.admin_ai.models import FeatureGrant

        have = set(FeatureGrant.objects.filter(key=params["key"], user_id__in=active).active(now)
                   .values_list("user_id", flat=True))
    else:
        have = set(_held_package(active, params["package_code"], now).values_list("user_id", flat=True))
    me = getattr(batch.committer or batch.actor, "pk", None)
    own = {me} if action == "grant" and me in active else set()  # grant never goes to yourself
    todo = active - have - own
    return {
        "would_apply": len(todo),
        "would_reactivate": len(todo & reactivate),
        "would_skip_existing": len(have),
        "would_skip_not_allowed": len(ids) - len(active) + len(own - have),
        "would_skip_no_account": sum(1 for r in rows if r.status == "new" or (r.existing or {}).get("kind") == "contact"),
        "would_skip_duplicate": sum(1 for r in rows if r.status == "duplicate"),
        "invalid": sum(1 for r in rows if r.status == "invalid"),
        "counts": batch.counts,
    }
