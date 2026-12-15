"""People import: save a batch, fix a row, commit, undo, error file (P24-A1 T4, T5, T7).

Every state change writes one AdminAuditLog row (counts and ids only, no names, emails or
phones). Raw cells are cleared after the commit, except on rows that failed, so the error
file can still be downloaded and fixed. Undo also clears those.
"""
import csv
import hashlib
import io
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from api.core.audit import record
from api.ops import services as approvals
from api.ops.models import ApprovalRequest
from services import people_import as pi

from . import account_actions
from .account_actions import ACTIONS as ACCOUNT_ACTIONS
from .adapters import UNDO_WINDOW, ParamsRefused, get_adapter
from .matching import classify
from .models import ImportBatch, ImportRow

logger = logging.getLogger(__name__)

PROGRESS_EVERY = 25
APPROVAL_TYPE = "people_import"


class ImportRefused(Exception):
    """A request the staff member can fix. ``status`` is the HTTP code to answer with, ``code`` a
    stable name the screen shows as a message in the staff member's language."""

    def __init__(self, message, status=400, code=""):
        super().__init__(message)
        self.status, self.code = status, code


def approval_threshold():
    return int(getattr(settings, "PEOPLE_IMPORT_APPROVAL_ROWS", 200))


def invites_per_hour():
    return int(getattr(settings, "PEOPLE_INVITES_PER_HOUR", 300))


def _setting(name, default):
    return int(getattr(settings, name, default))


def purge_ttl():
    return timedelta(hours=_setting("PEOPLE_IMPORT_PURGE_HOURS", 24))


def stall_after():
    return timedelta(minutes=_setting("PEOPLE_IMPORT_STALL_MINUTES", 30))


def _by(actor):
    """Rows of batches this person committed (a batch committed before the committer column
    existed counts for its creator)."""
    return models.Q(batch__committer=actor) | models.Q(batch__committer__isnull=True, batch__actor=actor)


def _invite_load(actor, now):
    """Invites sent plus invites already queued by committing batches: (actor, global) x (hour, day)."""
    queued = ImportRow.objects.filter(
        batch__status=ImportBatch.Status.COMMITTING, batch__action="invite", status="new", outcome=""
    )
    # Undo must not free the cap: count every invited row, even after it became undone or kept_in_use.
    sent = ImportRow.objects.filter(
        batch__action="invite", outcome__in=("invited", "undone", "kept_in_use"), acted_at__isnull=False
    )
    hour, day = now - timedelta(hours=1), now - timedelta(hours=24)
    mine = _by(actor)
    return {
        "actor_hour": queued.filter(mine).count() + sent.filter(mine, acted_at__gte=hour).count(),
        "actor_day": queued.filter(mine).count() + sent.filter(mine, acted_at__gte=day).count(),
        "all_hour": queued.count() + sent.filter(acted_at__gte=hour).count(),
        "all_day": queued.count() + sent.filter(acted_at__gte=day).count(),
    }


def _check_invite_limits(actor, n, now):
    load = _invite_load(actor, now)
    limits = {
        "actor_hour": _setting("PEOPLE_INVITES_PER_HOUR", 300),
        "actor_day": _setting("PEOPLE_INVITES_PER_DAY", 1000),
        "all_hour": _setting("PEOPLE_INVITES_ALL_PER_HOUR", 600),
        "all_day": _setting("PEOPLE_INVITES_ALL_PER_DAY", 2000),
    }
    if any(load[k] + n > limits[k] for k in limits):
        raise ImportRefused("Too many invites this hour or day. Try again later.", 429, "invite_limit")


def scoped(user):
    """The batches this staff member may touch: their own, or every batch for a super admin.

    Every route looks a batch up through this, so another staff member's batch is a plain 404
    (it holds names, emails and phones).
    """
    batches = ImportBatch.objects.all()
    return batches if getattr(user, "is_superuser", False) else batches.filter(actor=user)


def _approval_open(batch):
    """True while a request for this batch is waiting or approved: the batch is frozen."""
    if not batch.approval_id:
        return False
    return ApprovalRequest.objects.filter(pk=batch.approval_id, status__in=("pending", "approved")).exists()


def csv_safe(value):
    """Stop spreadsheet formulas: a cell starting with = + - @ (or tab / CR) gets a leading quote."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


# ------------------------------------------------------------------ create + fix

def create_batch(actor, *, kind, data, sheet=None, adapter="people", target=None):
    get_adapter(adapter)  # fail early on an unknown kind
    result = pi.preview(kind=kind, data=data, sheet=sheet)
    items = result["rows"]
    counts = classify(items)
    raw = data if isinstance(data, (bytes, bytearray)) else str(data).encode("utf-8")
    with transaction.atomic():
        batch = ImportBatch.objects.create(
            actor=actor, source_hash=hashlib.sha256(raw).hexdigest(), source_kind=kind, counts=counts,
            adapter=adapter, target=target or {},
        )
        ImportRow.objects.bulk_create([_row(batch, it) for it in items])
        record(actor, "import_preview_saved", "ImportBatch", object_id=batch.pk,
               changes={"counts": counts, "kind": kind, "adapter": adapter, "target": target or {}})
    return batch, result["meta"]


def _row(batch, it):
    return ImportRow(
        batch=batch, row_no=it["row_no"], raw=it["raw"], normalized=it["normalized"], status=it["status"],
        reasons=it["reasons"], existing=it["existing"],
    )


def _items(batch):
    return [
        {"row_no": r.row_no, "reasons": list(r.reasons), "normalized": dict(r.normalized)}
        for r in batch.rows.order_by("row_no")
    ]


def fix_row(actor, batch_id, row_no, fields):
    """Edit email, phone or names of one row of a batch still in preview, then re-check every row."""
    allowed = {"email", "phone", "first_name", "last_name"}
    if not isinstance(fields, dict) or not fields or set(fields) - allowed:
        raise ImportRefused("Send email, phone, first_name or last_name.", code="bad_fix")
    if any(not isinstance(v, str) or len(v) > pi.CELL_MAX for v in fields.values()):
        raise ImportRefused("Each value must be text.", code="bad_fix")
    with transaction.atomic():
        batch = scoped(actor).select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404, "not_found")
        if batch.status != ImportBatch.Status.PREVIEW:
            raise ImportRefused("Only a batch that is not committed can be edited.", 409, "already_committed")
        if _approval_open(batch):
            raise ImportRefused("This batch is waiting for or has an approval, so it is frozen. "
                                "Start a new batch to change it.", 409, "batch_frozen")
        row = batch.rows.filter(row_no=row_no).first()
        if row is None:
            raise ImportRefused("Row not found.", 404, "not_found")
        n = dict(row.normalized)
        reasons = []
        if "email" in fields:
            n["email"], err = pi.normalize_email(fields["email"])
            reasons += ["invalid_email"] if err == "invalid_email" else []
        elif row.reasons and "invalid_email" in row.reasons:
            reasons.append("invalid_email")
        if "phone" in fields:
            n["phone"], err = pi.normalize_phone(fields["phone"])
            reasons += ["invalid_phone"] if err == "invalid_phone" else []
        elif row.reasons and "invalid_phone" in row.reasons:
            reasons.append("invalid_phone")
        for key in ("first_name", "last_name"):
            if key in fields:
                n[key] = fields[key].strip()[:150]
        if not n.get("email") and not n.get("phone") and not reasons:
            reasons.append("no_contact")
        row.normalized, row.reasons = n, reasons
        row.save(update_fields=["normalized", "reasons"])
        items = _items(batch)
        counts = classify(items)
        by_no = {i["row_no"]: i for i in items}
        rows = list(batch.rows.all())
        for r in rows:
            r.status, r.existing = by_no[r.row_no]["status"], by_no[r.row_no]["existing"]
        ImportRow.objects.bulk_update(rows, ["status", "existing"])
        batch.counts = counts
        batch.save(update_fields=["counts"])
        record(actor, "import_row_fixed", "ImportBatch", object_id=batch.pk,
               changes={"row_no": row_no, "fields": sorted(fields), "counts": counts})
    return batch, by_no[row_no]


# ------------------------------------------------------------------ commit

def _actionable(batch, action=None):
    return batch.rows.filter(status__in=get_adapter(batch.adapter).actionable_for(action)).count()


def _clean_params(adapter, actor, action, params, reason):
    try:
        return adapter.clean_params(actor, action, params, reason)
    except ParamsRefused as exc:
        raise ImportRefused(str(exc), exc.status, exc.code) from exc


def _approved_params(params):
    """The settings an approval covers. The grant reason is not one of them: the reason the
    approver saw is the approval's own reason, and that is the one a run uses (see request_commit)."""
    return {k: v for k, v in (params or {}).items() if k != "reason"}


def _approval_state(batch, actor, action, n, params=None):
    """Return (request, ok). ok is True when an approved, matching request can be used."""
    req = ApprovalRequest.objects.filter(pk=batch.approval_id).first() if batch.approval_id else None
    p = (req.payload or {}) if req else {}
    same = bool(req) and p.get("type") == APPROVAL_TYPE and p.get("batch_id") == batch.pk \
        and p.get("action") == action and p.get("rows") == n and req.requested_by_id == actor.pk \
        and (p.get("params") or {}) == _approved_params(params)  # the approved settings are the ones that run
    if not same or req.status in ("rejected", "expired", "cancelled", "executed"):
        return None, False
    if req.status == "approved":
        if req.decided_by_id is None or req.decided_by_id == actor.pk:
            return req, False  # no self-approval, even if the row was edited by hand
        return req, True
    return req, False


def _is_account_action(batch, action):
    """The account actions belong to the people adapter. Another adapter (the cohort roster also
    has an "enrol") keeps its own rule."""
    return batch.adapter == "people" and action in ACCOUNT_ACTIONS


def _approval_limit(batch, action):
    """Rows a staff member may run in 24 hours without approval; None = never needs approval.

    Enrol, grant and package use the same limit as the bulk actions (USERS_BULK_APPROVAL_ROWS);
    tag and segment need none, as in bulk.
    """
    if _is_account_action(batch, action) and action in ("tag", "segment"):
        return None
    if _is_account_action(batch, action):
        from api.users import bulk

        return bulk.approval_threshold()
    return approval_threshold()


def dry_run(actor, batch_id, *, action, params=None, reason=""):
    """What a commit would do. Same checks as the commit, writes nothing (no row, no audit)."""
    batch = scoped(actor).select_related("actor").filter(pk=batch_id).first()
    if batch is None:
        raise ImportRefused("Batch not found.", 404, "not_found")
    if batch.status != ImportBatch.Status.PREVIEW:
        raise ImportRefused("This batch was already committed.", 409, "already_committed")
    adapter = get_adapter(batch.adapter)
    problems = adapter.validate(batch, action)
    if problems:
        raise ImportRefused(" ".join(problems), code="cannot_commit")
    clean = _clean_params(adapter, actor, action, params, reason)
    batch.committer = actor  # the "not yourself" check is about who will commit (not saved)
    out = adapter.dry_run(batch, action, clean)
    out["action"] = action
    # The same row count the commit uses (rows of the right status, not people who would change),
    # so "no approval" here is never followed by an approval request at commit.
    out["approval_rows"] = _actionable(batch, action)
    out["approval_needed"] = _needs_approval(actor, batch, action, out["approval_rows"], timezone.now())
    return out


def _needs_approval(actor, batch, action, n, now):
    limit = _approval_limit(batch, action)
    if limit is None:
        return False
    since = now - timedelta(hours=24)
    if _is_account_action(batch, action):
        recent = ImportRow.objects.filter(
            _by(actor), batch__commit_started_at__gte=since, batch__adapter="people",
            batch__action__in=list(ACCOUNT_ACTIONS), status="existing").exclude(batch=batch).count()
    else:
        # Splitting a big list into small batches must not skip approval: count what this staff
        # member started in the last 24 hours (undone and failed batches count too).
        recent = ImportRow.objects.filter(
            _by(actor), batch__commit_started_at__gte=since, status="new").exclude(batch=batch).count()
    return n > limit or n + recent > limit


def request_commit(actor, batch_id, *, action, adults_attested, reason="", params=None, now=None):
    """Start a commit. Returns ("started", batch) or ("approval", request)."""
    now = now or timezone.now()
    with transaction.atomic():
        batch = scoped(actor).select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404, "not_found")
        if batch.status != ImportBatch.Status.PREVIEW:
            raise ImportRefused("This batch was already committed.", 409, "already_committed")
        adapter = get_adapter(batch.adapter)
        problems = adapter.validate(batch, action)
        if problems:
            raise ImportRefused(" ".join(problems), code="cannot_commit")
        params = _clean_params(adapter, actor, action, params, reason)
        if action in ("invite", "create") and adults_attested is not True:
            raise ImportRefused("Confirm that everyone on the list is 18 or older (adults_attested).",
                                code="adults_required")
        n = _actionable(batch, action)
        if n == 0:
            raise ImportRefused("No new rows to add.", code="nothing_to_do")
        # One commit at a time per staff member, so the counts below cannot race.
        # shortcut: the global invite caps can still be passed by two staff committing at the
        # same instant; add an advisory lock if that ever matters.
        get_user_model().objects.select_for_update().filter(pk=actor.pk).first()
        if action == "invite":
            _check_invite_limits(actor, n, now)
        req = None
        if _needs_approval(actor, batch, action, n, now):
            req, ok = _approval_state(batch, actor, action, n, params)
            if ok and "reason" in params:
                params = {**params, "reason": req.reason[:300]}  # the reason the approver saw
            if not ok:
                if req is None:
                    if _approval_open(batch):
                        # A pending or approved request for other settings stays as it is: it is
                        # not replaced and not voided by a commit with different settings.
                        raise ImportRefused(
                            "This batch already has an approval request for other settings. "
                            "Start a new batch to change them.", 409, "approval_other_settings")
                    if not (reason or "").strip():
                        raise ImportRefused("A reason is required: this batch needs approval.", code="reason_required")
                    try:
                        req = approvals.request(
                            "other",
                            {"type": APPROVAL_TYPE, "batch_id": batch.pk, "action": action, "rows": n,
                             **({"params": _approved_params(params)} if params else {})},
                            actor, reason,
                        )
                    except ValidationError as exc:
                        raise ImportRefused(" ".join(exc.messages), code="approval_failed") from exc
                    batch.approval_id = req.pk
                    batch.save(update_fields=["approval_id"])
                return "approval", req
        batch.action, batch.adults_attested = action, action in ("invite", "create")
        batch.committer = actor  # rights, "not yourself" and the audit follow whoever commits
        if params:  # ids, a module key and days only; kept so the job, the undo and the audit read the same
            batch.target = {**(batch.target or {}), "params": params}
        batch.status = ImportBatch.Status.COMMITTING
        batch.progress = {"done": 0, "total": batch.rows.count()}
        batch.commit_started_at = batch.heartbeat_at = now
        batch.save(update_fields=["action", "adults_attested", "committer", "target", "status", "progress",
                                  "commit_started_at", "heartbeat_at"])
        if req is not None:
            approvals.mark_executed(req, actor)
        record(actor, "import_commit_started", "ImportBatch", object_id=batch.pk,
               changes={"action": action, "rows": n, "adults_attested": batch.adults_attested,
                        **({"params": {k: v for k, v in params.items() if k != "reason"}} if params else {})},
               reason=(params or {}).get("reason"), approval_id=str(req.pk) if req else None)
    return "started", batch


def enqueue_commit(batch_id):
    import django_rq

    from .jobs import run_commit

    django_rq.get_queue("default").enqueue(run_commit, batch_id)  # shortcut: no retry; rerun by hand if it dies


def run_commit_batch(batch_id, now=None):
    """The work of the background job. Safe to run twice: rows that have an outcome are skipped."""
    batch = ImportBatch.objects.select_related("actor", "committer").filter(pk=batch_id).first()
    if batch is None or batch.status != ImportBatch.Status.COMMITTING:
        return None
    adapter = get_adapter(batch.adapter)
    ctx = {"action": batch.action, "now": now or timezone.now()}
    adapter.prepare(batch, ctx)  # one query for what apply needs, not one per row
    done = 0
    try:
        # Rows are taken one at a time under a row lock that skips rows another worker holds,
        # so two workers (or a resume next to a slow job) never apply the same row twice.
        for pk in list(batch.rows.filter(outcome="").order_by("row_no").values_list("pk", flat=True)):
            row = _take_row(batch, adapter, ctx, pk)
            if row is None:
                continue
            try:
                adapter.finish(batch, row, ctx)
            except Exception as exc:
                logger.warning("people import finish failed: %s", type(exc).__name__)
                row.error = "invite_failed"
                row.save(update_fields=["error"])
            done += 1
            if done % PROGRESS_EVERY == 0:
                ImportBatch.objects.filter(pk=batch.pk).update(
                    progress={"done": done, "total": batch.progress.get("total", 0)},
                    heartbeat_at=timezone.now())
    except Exception as exc:
        logger.error("people import job failed: %s", type(exc).__name__)
        ImportBatch.objects.filter(pk=batch.pk).update(status=ImportBatch.Status.FAILED)
        raise
    return _finish(batch, ctx["now"])


def _take_row(batch, adapter, ctx, pk):
    """Lock one pending row (skip it if another worker holds it), apply it, save it. None if skipped.

    No select_related: Postgres cannot lock the nullable side of an outer join.
    """
    try:
        with transaction.atomic():
            row = (ImportRow.objects.select_for_update(skip_locked=True, of=("self",))
                   .filter(pk=pk, outcome="").first())
            if row is None:
                return None
            row.outcome, row.error = adapter.apply(batch, row, ctx)
            row.acted_at = timezone.now()
            row.save()
            return row
    except Exception as exc:  # one bad row must not stop the batch; no data in the log
        kind = "already_exists" if isinstance(exc, IntegrityError) else "unexpected"
        if kind == "unexpected":
            logger.warning("people import row failed: %s", type(exc).__name__)
        row = ImportRow.objects.get(pk=pk)
        row.outcome, row.error, row.user, row.contact = "error", kind, None, None
        row.acted_at = timezone.now()
        row.save()
        return row


def _finish(batch, now):
    with transaction.atomic():
        batch = ImportBatch.objects.select_for_update().get(pk=batch.pk)
        rows = batch.rows.all()
        if batch.status != ImportBatch.Status.COMMITTING or rows.filter(outcome="").exists():
            return batch  # another worker still holds rows: it will finish the batch
        tally = {}
        for outcome in rows.values_list("outcome", flat=True):
            tally[outcome] = tally.get(outcome, 0) + 1
        # Raw cells go now, except on failed rows (the error file needs them until undo).
        rows.exclude(outcome="error").update(raw=[])
        batch.status = ImportBatch.Status.COMMITTED
        batch.committed_at = now
        batch.undo_deadline = now + UNDO_WINDOW
        batch.progress = {"done": rows.count(), "total": rows.count()}
        batch.counts = {**batch.counts, "outcomes": tally}
        batch.save()
        record(batch.committer or batch.actor, "import_commit_done", "ImportBatch", object_id=batch.pk,
               changes={"action": batch.action, "outcomes": tally},
               approval_id=str(batch.approval_id) if batch.approval_id else None)
    return batch


# ------------------------------------------------------------------ undo

def undo_batch(actor, batch_id, now=None):
    now = now or timezone.now()
    with transaction.atomic():
        batch = scoped(actor).select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404, "not_found")
        if is_stalled(batch, now):  # a job that died: treat as failed so it can be undone
            batch.status = ImportBatch.Status.FAILED
        if batch.status == ImportBatch.Status.FAILED:
            pass  # a failed or stalled batch has no deadline: staff may undo what it did so far
        elif batch.status != ImportBatch.Status.COMMITTED:
            raise ImportRefused("Only a committed batch can be undone.", 409, "undo_not_committed")
        elif batch.undo_deadline is None or now > batch.undo_deadline:
            raise ImportRefused("The 24 hour undo window has passed.", 409, "undo_window")
        # Undoing a grant needs the same right as making it (same rule as revoke).
        if (batch.action == "grant" and not actor.is_superuser) or (
                batch.action == "package" and not account_actions.has_package_permission(actor)):
            raise ImportRefused("You do not have the right to undo this kind of grant.", 403, "forbidden")
        adapter = get_adapter(batch.adapter)
        ctx = {"action": batch.action, "now": now, "actor": actor}
        tally = {}
        deleted, kept = [], []
        for row in batch.rows.order_by("row_no"):
            user_id = row.user_id
            try:
                with transaction.atomic():  # one savepoint per row: one failure never aborts the rest
                    new = adapter.undo(batch, row, ctx)
            except Exception as exc:
                logger.warning("people import undo row failed: %s", type(exc).__name__)
                tally["undo_failed"] = tally.get("undo_failed", 0) + 1
                continue  # outcome stays as it was, so a second undo retries this row
            if user_id and row.outcome in ("invited", "created_user"):
                (deleted if new == "undone" else kept).append(user_id)
            row.outcome = new
            if new == "undone":  # the account or contact is gone: do not point at it
                row.user = row.contact = None
            row.raw = []
            row.save()
            tally[new] = tally.get(new, 0) + 1
        # Leave the batch open for another undo when some rows could not be handled.
        if not tally.get("undo_failed"):
            batch.status = ImportBatch.Status.UNDONE
        batch.counts = {**batch.counts, "undo": tally}
        batch.save(update_fields=["status", "counts"])
        record(actor, "import_undone", "ImportBatch", object_id=batch.pk,
               changes={"undo": tally, "deleted_user_ids": deleted, "kept_user_ids": kept})
    return batch


# ------------------------------------------------------------------ resume, purge

def is_stalled(batch, now):
    """A committing batch whose job has shown no sign of life for a while."""
    last = batch.heartbeat_at or batch.commit_started_at
    return batch.status == ImportBatch.Status.COMMITTING and last is not None and now - last > stall_after()


def resume_batch(batch_id, actor=None, now=None):
    """Restart the job of a failed or stalled batch. Rows that already have an outcome are skipped."""
    now = now or timezone.now()
    with transaction.atomic():
        batch = ImportBatch.objects.select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404, "not_found")
        if not (batch.status == ImportBatch.Status.FAILED or is_stalled(batch, now)):
            raise ImportRefused("Only a failed or stalled batch can be resumed.", 409)
        batch.status, batch.heartbeat_at = ImportBatch.Status.COMMITTING, now
        batch.save(update_fields=["status", "heartbeat_at"])
        if actor is not None:
            record(actor, "import_resumed", "ImportBatch", object_id=batch.pk, changes={})
    transaction.on_commit(lambda: enqueue_commit(batch.pk))
    return batch


def purge_stale(now=None):
    """Drop raw cells and parsed personal data of batches nobody finished (older than the TTL).

    Preview batches past the TTL become "expired" and lose raw, normalized and existing. Failed
    rows of finished batches keep only their reason code. Counts and statuses stay.
    """
    now = now or timezone.now()
    cutoff = now - purge_ttl()
    stats = {"expired": 0, "rows_cleared": 0}
    wipe = {"raw": [], "normalized": {}, "existing": {}}
    for batch in ImportBatch.objects.filter(status=ImportBatch.Status.PREVIEW, created_at__lt=cutoff):
        with transaction.atomic():
            stats["rows_cleared"] += batch.rows.update(**wipe)
            batch.status, batch.purged_at = ImportBatch.Status.EXPIRED, now
            batch.save(update_fields=["status", "purged_at"])
            record(None, "import_purged", "ImportBatch", object_id=batch.pk, changes={"why": "preview_ttl"})
        stats["expired"] += 1
    finished = ImportBatch.objects.filter(
        purged_at__isnull=True, status__in=(ImportBatch.Status.COMMITTED, ImportBatch.Status.FAILED,
                                            ImportBatch.Status.UNDONE),
    ).filter(models.Q(committed_at__lt=cutoff) | models.Q(committed_at__isnull=True, created_at__lt=cutoff))
    for batch in finished:
        with transaction.atomic():
            n = batch.rows.filter(outcome="error").update(**wipe)
            n += batch.rows.exclude(raw=[]).update(raw=[])
            stats["rows_cleared"] += n
            batch.purged_at = now
            batch.save(update_fields=["purged_at"])
            if n:
                record(None, "import_purged", "ImportBatch", object_id=batch.pk, changes={"why": "failed_rows_ttl"})
    return stats


# ------------------------------------------------------------------ error file

def errors_csv(batch):
    """CSV text of rows that were invalid or failed. Cells that start with = + - @ get a quote."""
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["row", "problem", "email", "phone", "first_name", "last_name", "original_cells"])
    bad = batch.rows.filter(status="invalid") | batch.rows.filter(outcome="error")
    for r in bad.order_by("row_no"):
        n = r.normalized
        problem = ";".join(r.reasons) if r.status == "invalid" else r.error
        w.writerow([r.row_no] + [csv_safe(v) for v in (
            problem, n.get("email"), n.get("phone"), n.get("first_name"), n.get("last_name"),
            " | ".join(map(str, r.raw)))])
    return out.getvalue()
