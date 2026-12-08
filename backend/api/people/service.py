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
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from api.core.audit import record
from api.ops import services as approvals
from api.ops.models import ApprovalRequest
from services import people_import as pi

from .adapters import UNDO_WINDOW, get_adapter
from .matching import classify
from .models import ImportBatch, ImportRow

logger = logging.getLogger(__name__)

PROGRESS_EVERY = 25
APPROVAL_TYPE = "people_import"


class ImportRefused(Exception):
    """A request the staff member can fix. ``status`` is the HTTP code to answer with."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def approval_threshold():
    return int(getattr(settings, "PEOPLE_IMPORT_APPROVAL_ROWS", 200))


def invites_per_hour():
    return int(getattr(settings, "PEOPLE_INVITES_PER_HOUR", 300))


def csv_safe(value):
    """Stop spreadsheet formulas: a cell starting with = + - @ (or tab / CR) gets a leading quote."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


# ------------------------------------------------------------------ create + fix

def create_batch(actor, *, kind, data, sheet=None):
    result = pi.preview(kind=kind, data=data, sheet=sheet)
    items = result["rows"]
    counts = classify(items)
    raw = data if isinstance(data, (bytes, bytearray)) else str(data).encode("utf-8")
    with transaction.atomic():
        batch = ImportBatch.objects.create(
            actor=actor, source_hash=hashlib.sha256(raw).hexdigest(), source_kind=kind, counts=counts,
        )
        ImportRow.objects.bulk_create([_row(batch, it) for it in items])
        record(actor, "import_preview_saved", "ImportBatch", object_id=batch.pk,
               changes={"counts": counts, "kind": kind})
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
        raise ImportRefused("Send email, phone, first_name or last_name.")
    if any(not isinstance(v, str) or len(v) > pi.CELL_MAX for v in fields.values()):
        raise ImportRefused("Each value must be text.")
    with transaction.atomic():
        batch = ImportBatch.objects.select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404)
        if batch.status != ImportBatch.Status.PREVIEW:
            raise ImportRefused("Only a batch that is not committed can be edited.", 409)
        row = batch.rows.filter(row_no=row_no).first()
        if row is None:
            raise ImportRefused("Row not found.", 404)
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

def _actionable(batch):
    return batch.rows.filter(status="new").count()


def _approval_state(batch, actor, action, n):
    """Return (request, ok). ok is True when an approved, matching request can be used."""
    req = ApprovalRequest.objects.filter(pk=batch.approval_id).first() if batch.approval_id else None
    p = (req.payload or {}) if req else {}
    same = bool(req) and p.get("type") == APPROVAL_TYPE and p.get("batch_id") == batch.pk \
        and p.get("action") == action and p.get("rows") == n and req.requested_by_id == actor.pk
    if not same or req.status in ("rejected", "expired", "cancelled", "executed"):
        return None, False
    if req.status == "approved":
        if req.decided_by_id is None or req.decided_by_id == actor.pk:
            return req, False  # no self-approval, even if the row was edited by hand
        return req, True
    return req, False


def request_commit(actor, batch_id, *, action, adults_attested, reason="", now=None):
    """Start a commit. Returns ("started", batch) or ("approval", request)."""
    now = now or timezone.now()
    with transaction.atomic():
        batch = ImportBatch.objects.select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404)
        if batch.status != ImportBatch.Status.PREVIEW:
            raise ImportRefused("This batch was already committed.", 409)
        adapter = get_adapter(batch.adapter)
        problems = adapter.validate(batch, action)
        if problems:
            raise ImportRefused(" ".join(problems))
        if action in ("invite", "create") and adults_attested is not True:
            raise ImportRefused("Confirm that everyone on the list is 18 or older (adults_attested).")
        n = _actionable(batch)
        if n == 0:
            raise ImportRefused("No new rows to add.")
        if action == "invite":
            used = ImportRow.objects.filter(
                batch__actor=actor, outcome="invited", acted_at__gte=now - timedelta(hours=1)
            ).count()
            if used + n > invites_per_hour():
                raise ImportRefused("Too many invites this hour. Try again later.", 429)
        req = None
        if n > approval_threshold():
            req, ok = _approval_state(batch, actor, action, n)
            if not ok:
                if req is None:
                    if not (reason or "").strip():
                        raise ImportRefused("A reason is required: this batch needs approval.")
                    try:
                        req = approvals.request(
                            "other",
                            {"type": APPROVAL_TYPE, "batch_id": batch.pk, "action": action, "rows": n},
                            actor, reason,
                        )
                    except ValidationError as exc:
                        raise ImportRefused(" ".join(exc.messages)) from exc
                    batch.approval_id = req.pk
                    batch.save(update_fields=["approval_id"])
                return "approval", req
        batch.action, batch.adults_attested = action, action in ("invite", "create")
        batch.status = ImportBatch.Status.COMMITTING
        batch.progress = {"done": 0, "total": batch.rows.count()}
        batch.save(update_fields=["action", "adults_attested", "status", "progress"])
        if req is not None:
            approvals.mark_executed(req, actor)
        record(actor, "import_commit_started", "ImportBatch", object_id=batch.pk,
               changes={"action": action, "rows": n, "adults_attested": batch.adults_attested},
               approval_id=str(req.pk) if req else None)
    return "started", batch


def enqueue_commit(batch_id):
    import django_rq

    from .jobs import run_commit

    django_rq.get_queue("default").enqueue(run_commit, batch_id)  # shortcut: no retry; rerun by hand if it dies


def run_commit_batch(batch_id, now=None):
    """The work of the background job. Safe to run twice: rows that have an outcome are skipped."""
    batch = ImportBatch.objects.select_related("actor").filter(pk=batch_id).first()
    if batch is None or batch.status != ImportBatch.Status.COMMITTING:
        return None
    adapter = get_adapter(batch.adapter)
    ctx = {"action": batch.action, "now": now or timezone.now()}
    done = 0
    try:
        for row in batch.rows.filter(outcome="").order_by("row_no"):
            try:
                with transaction.atomic():
                    row.outcome, row.error = adapter.apply(batch, row, ctx)
                    row.acted_at = timezone.now()
                    row.save()
            except IntegrityError:
                row.outcome, row.error, row.user, row.contact = "error", "already_exists", None, None
                row.acted_at = timezone.now()
                row.save()
            except Exception as exc:  # one bad row must not stop the batch; no data in the log
                logger.warning("people import row failed: %s", type(exc).__name__)
                row.outcome, row.error, row.user, row.contact = "error", "unexpected", None, None
                row.acted_at = timezone.now()
                row.save()
            try:
                adapter.finish(batch, row, ctx)
            except Exception as exc:
                logger.warning("people import finish failed: %s", type(exc).__name__)
                row.error = "invite_failed"
                row.save(update_fields=["error"])
            done += 1
            if done % PROGRESS_EVERY == 0:
                ImportBatch.objects.filter(pk=batch.pk).update(progress={"done": done, "total": batch.progress.get("total", 0)})
    except Exception as exc:
        logger.error("people import job failed: %s", type(exc).__name__)
        ImportBatch.objects.filter(pk=batch.pk).update(status=ImportBatch.Status.FAILED)
        raise
    return _finish(batch, ctx["now"])


def _finish(batch, now):
    with transaction.atomic():
        batch = ImportBatch.objects.select_for_update().get(pk=batch.pk)
        rows = batch.rows.all()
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
        record(batch.actor, "import_commit_done", "ImportBatch", object_id=batch.pk,
               changes={"action": batch.action, "outcomes": tally},
               approval_id=str(batch.approval_id) if batch.approval_id else None)
    return batch


# ------------------------------------------------------------------ undo

def undo_batch(actor, batch_id, now=None):
    now = now or timezone.now()
    with transaction.atomic():
        batch = ImportBatch.objects.select_for_update().filter(pk=batch_id).first()
        if batch is None:
            raise ImportRefused("Batch not found.", 404)
        if batch.status != ImportBatch.Status.COMMITTED:
            raise ImportRefused("Only a committed batch can be undone.", 409)
        if batch.undo_deadline is None or now > batch.undo_deadline:
            raise ImportRefused("The 24 hour undo window has passed.", 409)
        adapter = get_adapter(batch.adapter)
        ctx = {"action": batch.action, "now": now}
        tally = {}
        for row in batch.rows.order_by("row_no"):
            with transaction.atomic():
                new = adapter.undo(batch, row, ctx)
            row.outcome = new
            if new == "undone":  # the account or contact is gone: do not point at it
                row.user = row.contact = None
            row.raw = []
            row.save()
            tally[new] = tally.get(new, 0) + 1
        batch.status = ImportBatch.Status.UNDONE
        batch.counts = {**batch.counts, "undo": tally}
        batch.save(update_fields=["status", "counts"])
        record(actor, "import_undone", "ImportBatch", object_id=batch.pk, changes={"undo": tally})
    return batch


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
