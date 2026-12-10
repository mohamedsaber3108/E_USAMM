"""Import adapters and the step contract (P24-A1 T11).

An adapter is one kind of import. The commit job and the undo view call it through four
steps, so a new kind (for example the P19 roster) only has to register a class here:

    validate(batch)            -> list of problems that stop the commit (empty = fine)
    preview(batch)             -> dict summary for the screen (counts, what would happen)
    apply(batch, row, ctx)     -> (outcome, error) for one row; runs in its own savepoint
    undo(batch, row, ctx)      -> new outcome for one row; never removes anything in use
    finish(batch, row, ctx)    -> optional, after the row is saved (for example send a mail)

ctx is a dict with "action" and "now". Adapters never write audit rows or change the
batch status: the job and the views do that, so every kind is audited the same way.
"""
import os
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.db.models import ProtectedError, RestrictedError
from django.utils.encoding import force_bytes
from django.utils.html import escape
from django.utils.http import urlsafe_base64_encode

from .models import Contact

REGISTRY = {}
UNDO_WINDOW = timedelta(hours=24)


class ParamsRefused(Exception):
    """The staff member sent bad action settings. ``status`` is the HTTP code to answer with."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class ImportAdapter:
    name = ""
    actions = ()
    actionable = ("new",)  # row statuses the commit counts as work (the people kind adds new people)

    def actionable_for(self, action):
        return self.actionable

    def clean_params(self, actor, action, params, reason):
        """Check the settings of an action (course, tag, grant) and return only what is kept."""
        return {}

    def validate(self, batch, action):
        return []

    def preview(self, batch):
        return {}

    def dry_run(self, batch, action, params):
        """What a commit would do, read-only. Writes nothing."""
        n = batch.rows.filter(status__in=self.actionable_for(action)).count()
        return {"would_apply": n, "counts": batch.counts}

    def apply(self, batch, row, ctx):
        raise NotImplementedError

    def undo(self, batch, row, ctx):
        raise NotImplementedError

    def finish(self, batch, row, ctx):
        return None


def register(adapter):
    """Add an adapter. Registering the same name twice is a programming error."""
    if not adapter.name or adapter.name in REGISTRY:
        raise ImproperlyConfigured(f"Bad or duplicate import adapter name: {adapter.name!r}")
    REGISTRY[adapter.name] = adapter
    return adapter


def get_adapter(name):
    try:
        return REGISTRY[name]
    except KeyError:
        raise ImproperlyConfigured(f"No import adapter named {name!r}") from None


# --------------------------------------------------------------- people adapter

def _frontend_base():
    base = (os.getenv("FRONTEND_URL") or getattr(settings, "FRONTEND_URL", "") or "").strip()
    if not base.startswith(("http://", "https://")):
        base = (getattr(settings, "SITE_URL", "") or "").strip()
    return base.rstrip("/") if base.startswith(("http://", "https://")) else ""


def invite_link(user):
    """The existing set-password link (same token and path as send_password_reset_link)."""
    base = _frontend_base()
    if not base:
        raise ImproperlyConfigured("Set FRONTEND_URL or SITE_URL to send invites.")
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return f"{base}/reset-password/{uid}/{PasswordResetTokenGenerator().make_token(user)}/"


def queue_invite_email(user):
    """Queue the invite on the email queue. The category goes through the email allowlist.

    Shared by the import commit and the bulk invite (users.bulk), so both send the same mail.
    """
    import django_rq

    from api.core.tasks import send_email_in_background

    link = invite_link(user)
    name = escape(user.first_name or "")
    subject = "You have been invited to E-USAM"
    plain = (
        f"Hello {user.first_name},\n\nAn E-USAM account was created for you. "
        f"Set your password here: {link}\n\n"
        "E-USAM is for people aged 18 or older. If this is not for you, ignore this email."
    )
    html = (
        f"<p>Hello {name},</p><p>An E-USAM account was created for you. "
        f'<a href="{escape(link)}">Set your password</a>.</p>'
        "<p>E-USAM is for people aged 18 or older. If this is not for you, ignore this email.</p>"
    )
    django_rq.get_queue("email").enqueue(
        send_email_in_background, subject, html, [user.email],
        plain_body=plain, category="transactional",
    )


def user_in_use(user):
    """True when removing the account could lose someone's work: never delete these."""
    if user.is_staff or user.is_superuser or user.last_login is not None or user.has_usable_password():
        return True
    from api.access.models import Grant, UserRole
    from api.billing.models import EntitlementOverride
    from api.courses.models import Certificate, CourseEnrollment
    from api.payments.models import Order
    from api.programs.models import ProgramCertificate, ProgramEnrollment
    from api.simulations.models import SimulationCertificate

    if Order.objects.filter(user=user).exists():
        return True
    # Enrolments, grants / entitlements, roles and certificates: any one means the person has data.
    return any(
        m.objects.filter(user=user).exists()
        for m in (CourseEnrollment, ProgramEnrollment, Certificate, ProgramCertificate,
                  SimulationCertificate, Grant, UserRole, EntitlementOverride)
    )


# P24-A1-T6: actions on people who already have an account. Each one runs the same function
# as the matching bulk action (users.bulk), so access is given through the one existing path:
# enrol = course enrolment, tag = user tag, grant = FeatureGrant (super admin only, 1 to 90 days).
# import action -> (bulk action, outcome)
ACCOUNT_ACTIONS = {"enrol": ("enrol", "enrolled"), "tag": ("tag_add", "tagged"), "grant": ("grant", "granted")}
ACCOUNT_OUTCOMES = frozenset(o for _a, o in ACCOUNT_ACTIONS.values())


def _existing_user_ids(batch):
    return {r.existing.get("id") for r in batch.rows.filter(status="existing")
            if (r.existing or {}).get("kind") == "user"}


class PeopleAdapter(ImportAdapter):
    name = "people"
    actions = ("invite", "create", "contact", "enrol", "tag", "grant")

    def actionable_for(self, action):
        return ("existing",) if action in ACCOUNT_ACTIONS else self.actionable

    def clean_params(self, actor, action, params, reason):
        if action not in ACCOUNT_ACTIONS:
            return {}
        from api.users import bulk

        bulk_action = ACCOUNT_ACTIONS[action][0]
        try:
            bulk._check_who(actor, bulk_action)  # grant: super admin only, as in bulk
            clean = bulk.clean_params(bulk_action, params)
            if action == "enrol":
                bulk._course(clean)
            elif action == "tag":
                bulk._tag(clean)
            else:
                clean["reason"] = bulk.clean_reason(reason)
        except bulk.BulkRefused as exc:
            raise ParamsRefused(str(exc), exc.status) from exc
        return clean

    def dry_run(self, batch, action, params):
        if action not in ACCOUNT_ACTIONS:
            return super().dry_run(batch, action, params)
        from django.utils import timezone

        User = get_user_model()
        rows = list(batch.rows.all())
        ids = _existing_user_ids(batch)
        active = set(User.objects.filter(pk__in=ids, is_active=True).values_list("pk", flat=True))
        have, reactivate = set(), set()
        if action == "enrol":
            from api.courses.models import CourseEnrollment

            for uid, status in CourseEnrollment.objects.filter(
                    course_id=params["course_id"], user_id__in=active).values_list("user_id", "status"):
                (reactivate if status == "dropped" else have).add(uid)
        elif action == "tag":
            from api.users.models import UserTagLink

            have = set(UserTagLink.objects.filter(tag_id=params["tag_id"], user_id__in=active)
                       .values_list("user_id", flat=True))
        else:
            from api.admin_ai.models import FeatureGrant

            have = set(FeatureGrant.objects.filter(key=params["key"], user_id__in=active).active(timezone.now())
                       .values_list("user_id", flat=True))
        me = getattr(batch.actor, "pk", None)
        todo = {u for u in active if u not in have and (action != "grant" or u != me)}
        return {
            "would_apply": len(todo),
            "would_reactivate": len(todo & reactivate),
            "would_skip_existing": len(have),
            "would_skip_not_allowed": len(ids) - len(active) + (1 if action == "grant" and me in active and me not in have else 0),
            "would_skip_no_account": sum(1 for r in rows if r.status == "new" or (r.existing or {}).get("kind") == "contact"),
            "would_skip_duplicate": sum(1 for r in rows if r.status == "duplicate"),
            "invalid": sum(1 for r in rows if r.status == "invalid"),
            "counts": batch.counts,
        }

    def _apply_account(self, batch, row, ctx):
        from api.users import bulk

        if row.status == "duplicate":
            return "skipped_duplicate", ""
        if row.status == "new" or (row.existing or {}).get("kind") == "contact":
            return "skipped_no_account", ""
        if row.status != "existing":
            return "error", (row.reasons or ["invalid"])[0][:40]
        bulk_action, outcome = ACCOUNT_ACTIONS[ctx["action"]]
        actor, params = batch.actor, (batch.target or {}).get("params") or {}
        if bulk_action in bulk.SUPERUSER_ACTIONS and not actor.is_superuser:
            return "error", "not_allowed"  # the actor lost super admin after the preview
        user = get_user_model().objects.filter(pk=row.existing.get("id"), is_active=True).first()
        if user is None:
            return "error", "no_active_user"
        row.user = user
        skipped = {}
        try:
            affected, extra = getattr(bulk, "_do_" + bulk_action)(actor, {user.pk: user}, skipped, params, ctx["now"])
        except bulk.BulkRefused:
            return "error", "refused"
        if not affected:
            return ("skipped_not_allowed" if skipped.get("not_allowed") or skipped.get("inactive")
                    else "skipped_existing"), ""
        bulk._audit_each(actor, bulk_action, affected, params.get("reason"), None, None,
                         import_batch_id=batch.pk, **extra)
        return outcome, ""

    def _undo_account(self, batch, row, ctx):
        params = (batch.target or {}).get("params") or {}
        uid = row.user_id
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
        else:
            from api.admin_ai.models import FeatureGrant
            from api.core.audit import record

            grants = FeatureGrant.objects.filter(
                user_id=uid, key=params.get("key"), granted_by=batch.actor, created_at__gte=batch.created_at,
                revoked_at__isnull=True)
            ids = list(grants.values_list("pk", flat=True))
            grants.update(revoked_at=ctx["now"], revoked_by=ctx.get("actor") or batch.actor)
            for gid in ids:
                record(ctx.get("actor") or batch.actor, "import_grant_revoked", "User", object_id=uid,
                       changes={"grant_id": gid, "key": params.get("key"), "import_batch_id": batch.pk})
        return "undone"

    def validate(self, batch, action):
        problems = []
        if action not in self.actions:
            problems.append("Unknown action.")
        if action == "invite" and not _frontend_base():
            problems.append("The invite link address is not set (FRONTEND_URL).")
        return problems

    def preview(self, batch):
        return {"counts": batch.counts, "actions": list(self.actions)}

    def apply(self, batch, row, ctx):
        if ctx["action"] in ACCOUNT_ACTIONS:
            return self._apply_account(batch, row, ctx)
        if row.status == "existing":
            return "skipped_existing", ""
        if row.status == "duplicate":
            return "skipped_duplicate", ""
        if row.status != "new":
            return "error", (row.reasons or ["invalid"])[0][:40]
        n = row.normalized
        action = ctx["action"]
        if action == "contact":
            row.contact = Contact.objects.create(
                email=n.get("email") or "", phone=n.get("phone") or "",
                first_name=(n.get("first_name") or "")[:150], last_name=(n.get("last_name") or "")[:150],
                language=(n.get("language") or "")[:5], source_batch=batch,
            )
            return "created_contact", ""
        if not n.get("email"):
            return "error", "needs_email"
        row.user = get_user_model().objects.create_user(
            email=n["email"], password=None,
            first_name=(n.get("first_name") or "")[:30], last_name=(n.get("last_name") or "")[:30],
        )
        return ("invited" if action == "invite" else "created_user"), ""

    def finish(self, batch, row, ctx):
        if row.outcome != "invited" or row.user is None:
            return None
        queue_invite_email(row.user)
        return None

    def undo(self, batch, row, ctx):
        if row.outcome in ACCOUNT_OUTCOMES:
            return self._undo_account(batch, row, ctx)
        if row.outcome in ("invited", "created_user"):
            User = get_user_model()
            user = User.objects.select_for_update().filter(pk=row.user_id).first()
            if user is None:
                return "undone"
            if user.date_joined < batch.created_at or user_in_use(user):
                return "kept_in_use"  # kept (has data)
            try:
                with transaction.atomic():  # a protected link keeps this one account, not the batch
                    user.delete()
            except (ProtectedError, RestrictedError):
                return "kept_in_use"
            return "undone"
        if row.outcome == "created_contact":
            Contact.objects.filter(pk=row.contact_id, source_batch=batch).delete()
            return "undone"
        return row.outcome


register(PeopleAdapter())
