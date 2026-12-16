"""Bulk actions on users (P24-A2 T1, T2, T3). Backend only, plain filters (no segments yet).

Every change writes one AdminAuditLog row per user (ids only, no names or emails) and one
BulkRun row with the counts, all in the same transaction as the change (fail closed).

Approval: a list larger than USERS_BULK_APPROVAL_ROWS (counting what the same staff member
ran in the last 24 hours) is not run. It becomes an ops.ApprovalRequest(kind="other") that
holds the action, ids and parameters. A different super admin decides it. The requester then
runs it again with approval_id: the stored ids and parameters are used, never the ones sent
now. Tags never need approval. An export always does (kind="export", contains personal data).

Who may run what: staff run tag, invite, enrol and unenrol. Deactivate, grant and revoke are
superuser only, like the existing is_active switch and the feature grants.
"""
import csv
import hashlib
import io
import re
import zipfile
from datetime import timedelta
from xml.sax.saxutils import escape as xml_escape

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from api.admin_ai.flags import DEFAULTS as FLAG_KEYS
from api.admin_ai.models import FeatureGrant
from api.core.audit import record
from api.ops import services as approvals
from api.ops.models import ApprovalRequest
from api.people import adapters, service as people_service

from .models import BulkRun, UserTag, UserTagLink

APPROVAL_TYPE = "users_bulk"
EXPORT_TYPE = "users_export"
ACTIONS = ("tag_add", "tag_remove", "invite", "deactivate", "enrol", "unenrol", "grant", "revoke")
SUPERUSER_ACTIONS = frozenset({"deactivate", "grant", "revoke"})
NO_APPROVAL = frozenset({"tag_add", "tag_remove"})
EXPORT_COLUMNS = ("id", "email", "first_name", "last_name", "is_active", "date_joined", "last_login", "tags")
FORMULA_START = ("=", "+", "-", "@", "\t", "\r", "\n")
_XML_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")


class BulkRefused(Exception):
    """A request the staff member can fix. ``status`` is the HTTP code to answer with."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def enabled():
    return bool(getattr(settings, "USERS_BULK_ENABLED", False))


def max_ids():
    return int(getattr(settings, "USERS_BULK_MAX", 1000))


def approval_threshold():
    return int(getattr(settings, "USERS_BULK_APPROVAL_ROWS", 50))


def approval_ttl():
    """How long an approved request may be used (hours), counted from the decision."""
    return timedelta(hours=int(getattr(settings, "USERS_BULK_APPROVAL_TTL_HOURS", 24)))


def export_max_rows():
    return int(getattr(settings, "USERS_EXPORT_MAX_ROWS", 10000))


def _check_fresh(req, now):
    """An approval is used within the TTL, else a new approval is needed."""
    if req.decided_at is None or now > req.decided_at + approval_ttl():
        raise BulkRefused("This approval has expired. Ask for a new approval.", 410)


def _ids_hash(ids):
    return hashlib.sha256(",".join(str(i) for i in ids).encode()).hexdigest()


# ------------------------------------------------------------------ input checks

def clean_ids(raw):
    if not isinstance(raw, list) or not raw:
        raise BulkRefused("Send user_ids as a list of user ids.")
    if len(raw) > max_ids():
        raise BulkRefused(f"At most {max_ids()} users at a time.")
    if any(isinstance(i, bool) or not isinstance(i, int) or i < 1 for i in raw):
        raise BulkRefused("user_ids must be positive whole numbers.")
    return sorted(set(raw))


def _int(params, key):
    v = params.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise BulkRefused(f"{key} must be a positive whole number.")
    return v


def clean_params(action, params):
    """Return the parameters the action uses, nothing else (they are stored in the approval)."""
    if not isinstance(params, dict):
        params = {}
    if action in ("tag_add", "tag_remove"):
        return {"tag_id": _int(params, "tag_id")}
    if action in ("enrol", "unenrol"):
        return {"course_id": _int(params, "course_id")}
    if action == "grant":
        days = params.get("days")
        if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= FeatureGrant.MAX_DAYS:
            raise BulkRefused(f"days must be 1 to {FeatureGrant.MAX_DAYS}.")
        if params.get("key") not in FLAG_KEYS:
            raise BulkRefused("Unknown module key.")
        return {"key": params["key"], "days": days}
    if action == "revoke":
        if params.get("key") not in FLAG_KEYS:
            raise BulkRefused("Unknown module key.")
        return {"key": params["key"]}
    return {}


def clean_reason(reason, required=True):
    reason = reason.strip() if isinstance(reason, str) else ""
    if required and not 3 <= len(reason) <= 300:
        raise BulkRefused("A reason of 3 to 300 characters is required.")
    return reason


def _check_who(actor, action):
    if action not in ACTIONS:
        raise BulkRefused("Unknown action.")
    if action in SUPERUSER_ACTIONS and not actor.is_superuser:
        raise BulkRefused("Only a super admin may do this.", 403)


# ------------------------------------------------------------------ list filters (P24-A2 T4)

LIST_STATUSES = ("active", "inactive", "invited")
# shortcut: no package, source or consent filter yet (they need the P20 segment tables); add them there.


MAX_ID = 2147483647  # largest id a Postgres integer column holds; bigger values would give a 500 there


def ascii_number(raw, low, high):
    """Return int(raw) when raw is 1 to 10 plain ASCII digits and low <= value <= high, else None.
    str.isdigit() also accepts superscripts and Arabic-Indic digits, and int() then fails."""
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{1,10}", raw):
        return None
    value = int(raw)
    return value if low <= value <= high else None


def _filter_days(params, key):
    raw = params.get(key, "").strip()
    if not raw:
        return None
    value = ascii_number(raw, 1, 3650)
    if value is None:
        raise BulkRefused(f"{key} must be a whole number of days, 1 to 3650.")
    return value


def filter_users(qs, params, now=None):
    """Narrow the staff users list. ``params`` is request.query_params. Raises BulkRefused on a bad value.
    status: invited = active account, never signed in, no usable password (Django marks those with "!")."""
    now = now or timezone.now()
    status = params.get("status", "").strip()
    if status:
        if status not in LIST_STATUSES:
            raise BulkRefused("status must be active, inactive or invited.")
        invited = Q(is_active=True, last_login__isnull=True, password__startswith="!")
        qs = qs.filter(invited) if status == "invited" else \
            qs.filter(is_active=(status == "active")).exclude(invited)
    language = params.get("language", "").strip()
    if language:
        from .models import UserProfile

        if language not in dict(UserProfile.LANGUAGE_CHOICES):
            raise BulkRefused("Unknown language.")
        qs = qs.filter(profile__language=language)
    seen = _filter_days(params, "seen_within_days")
    if seen:
        qs = qs.filter(last_login__gte=now - timedelta(days=seen))
    unseen = _filter_days(params, "not_seen_for_days")
    if unseen:
        qs = qs.filter(Q(last_login__lt=now - timedelta(days=unseen)) | Q(last_login__isnull=True))
    course = params.get("course", "").strip()
    if course:
        course_id = ascii_number(course, 1, MAX_ID)
        if course_id is None:
            raise BulkRefused("course must be a course id (a whole number, 1 to 2147483647).")
        from api.courses.models import CourseEnrollment

        qs = qs.filter(pk__in=CourseEnrollment.objects.filter(course_id=course_id).values("user_id"))
    return qs


# ------------------------------------------------------------------ approval

def _recent_affected(actor, now):
    since = now - timedelta(hours=24)
    runs = BulkRun.objects.filter(actor=actor, created_at__gte=since).exclude(action__in=NO_APPROVAL)
    return sum(runs.values_list("requested", flat=True))


def _approved_request(actor, approval_id, action, now):
    """The approved, matching request for this staff member, locked. Raises BulkRefused otherwise."""
    req = ApprovalRequest.objects.select_for_update().filter(pk=approval_id).first()
    p = (req.payload or {}) if req else {}
    if req is None or p.get("type") != APPROVAL_TYPE or p.get("action") != action \
            or req.requested_by_id != actor.pk:
        raise BulkRefused("No matching approval request.", 404)
    if req.status != "approved":
        raise BulkRefused(f"This request is {req.status}.", 409)
    if req.decided_by_id is None or req.decided_by_id == actor.pk:
        raise BulkRefused("A different person must approve this.", 409)
    _check_fresh(req, now)
    return req


# ------------------------------------------------------------------ run

def run(actor, action, user_ids, params, reason, approval_id=None, request=None, now=None):
    """Run or ask approval. Returns ("done", result) or ("approval", ApprovalRequest)."""
    now = now or timezone.now()
    _check_who(actor, action)
    reason_needed = action not in NO_APPROVAL
    if approval_id is None:
        ids, params = clean_ids(user_ids), clean_params(action, params)
        reason = clean_reason(reason, required=reason_needed)
        if action == "grant":
            params["reason"] = reason  # kept in the approval, so the grant reads the same later
    with transaction.atomic():
        # One run at a time per staff member, so the 24 hour and invite counts cannot race.
        get_user_model().objects.select_for_update().filter(pk=actor.pk).first()
        req = None
        if approval_id is not None:
            req = _approved_request(actor, approval_id, action, now)
            ids, params = req.payload["user_ids"], req.payload["params"]
            reason = req.reason
        elif action not in NO_APPROVAL and (
                len(ids) > approval_threshold() or len(ids) + _recent_affected(actor, now) > approval_threshold()):
            req = approvals.request(
                "other", {"type": APPROVAL_TYPE, "action": action, "user_ids": ids, "params": params,
                          "count": len(ids)}, actor, reason)
            return "approval", req
        result = _execute(actor, action, ids, params, reason, req, request, now)
        BulkRun.objects.create(actor=actor, action=action, requested=len(ids), affected=result["affected"],
                               approval_id=req.pk if req else None)
        record(actor, "bulk_" + action, "User", object_id="bulk", object_repr=f"{len(ids)} users",
               changes={"requested": len(ids), "affected": result["affected"], "skipped": result["skipped"],
                        "params": params}, reason=reason or None, request=request,
               approval_id=str(req.pk) if req else None)
        if req is not None:
            approvals.mark_executed(req, actor)
    return "done", result


def _audit_each(actor, action, user_ids, reason, req, request, **extra):
    for uid in user_ids:
        record(actor, "bulk_" + action, "User", object_id=uid, object_repr=f"user {uid}",
               changes=extra, reason=reason or None, request=request,
               approval_id=str(req.pk) if req else None)


def _result(requested, affected_ids, skipped):
    skipped = {k: v for k, v in skipped.items() if v}
    return {"requested": requested, "affected": len(affected_ids), "skipped": skipped,
            "affected_ids": sorted(affected_ids)}


def _execute(actor, action, ids, params, reason, req, request, now):
    users = {u.pk: u for u in get_user_model().objects.filter(pk__in=ids)}
    skipped = {"not_found": len(ids) - len(users)}
    fn = globals()["_do_" + action]
    affected, extra = fn(actor, users, skipped, params, now)
    _audit_each(actor, action, affected, reason, req, request, **extra)
    return _result(len(ids), affected, skipped)


def _protected(actor, u):
    return u.pk == actor.pk or u.is_staff or u.is_superuser


def _tag(params):
    tag = UserTag.objects.filter(pk=params["tag_id"]).first()
    if tag is None:
        raise BulkRefused("Tag not found.", 404)
    return tag


def _do_tag_add(actor, users, skipped, params, now):
    tag = _tag(params)
    have = set(UserTagLink.objects.filter(tag=tag, user_id__in=users).values_list("user_id", flat=True))
    new = [pk for pk in users if pk not in have]
    UserTagLink.objects.bulk_create([UserTagLink(user_id=pk, tag=tag, added_by=actor) for pk in new])
    skipped["already_tagged"] = len(have)
    return new, {"tag_id": tag.pk}


def _do_tag_remove(actor, users, skipped, params, now):
    tag = _tag(params)
    links = UserTagLink.objects.filter(tag=tag, user_id__in=users)
    gone = list(links.values_list("user_id", flat=True))
    links.delete()
    skipped["not_tagged"] = len(users) - len(gone)
    return gone, {"tag_id": tag.pk}


def _do_invite(actor, users, skipped, params, now):
    if not adapters._frontend_base():
        raise BulkRefused("The invite link address is not set (FRONTEND_URL).")
    eligible, other = [], 0
    for u in users.values():
        if u.is_active and not u.is_staff and not u.is_superuser and u.last_login is None \
                and not u.has_usable_password() and u.email:
            eligible.append(u)
        else:
            other += 1
    skipped["not_eligible"] = other
    _check_invite_caps(actor, len(eligible), now)
    for u in eligible:
        # After the commit, so a rolled back run sends nothing. Same mail as the import invite.
        transaction.on_commit(lambda u=u: adapters.queue_invite_email(u))
    return [u.pk for u in eligible], {}


def _check_invite_caps(actor, n, now):
    """The import caps (PEOPLE_INVITES_*) count import invites and bulk invites together."""
    load = people_service._invite_load(actor, now)
    mine = BulkRun.objects.filter(action="invite", actor=actor)
    allrun = BulkRun.objects.filter(action="invite")
    hour, day = now - timedelta(hours=1), now - timedelta(hours=24)

    def total(qs, since):
        return sum(qs.filter(created_at__gte=since).values_list("affected", flat=True))

    load = {
        "actor_hour": load["actor_hour"] + total(mine, hour), "actor_day": load["actor_day"] + total(mine, day),
        "all_hour": load["all_hour"] + total(allrun, hour), "all_day": load["all_day"] + total(allrun, day),
    }
    limits = {
        "actor_hour": people_service._setting("PEOPLE_INVITES_PER_HOUR", 300),
        "actor_day": people_service._setting("PEOPLE_INVITES_PER_DAY", 1000),
        "all_hour": people_service._setting("PEOPLE_INVITES_ALL_PER_HOUR", 600),
        "all_day": people_service._setting("PEOPLE_INVITES_ALL_PER_DAY", 2000),
    }
    if any(load[k] + n > limits[k] for k in limits):
        raise BulkRefused("Too many invites this hour or day. Try again later.", 429)


def _do_deactivate(actor, users, skipped, params, now):
    todo = [u.pk for u in users.values() if not _protected(actor, u) and u.is_active]
    skipped["protected"] = sum(1 for u in users.values() if _protected(actor, u))
    skipped["already_inactive"] = sum(1 for u in users.values() if not _protected(actor, u) and not u.is_active)
    # Ending the sessions too: a deactivated account must not keep working tokens.
    get_user_model().objects.filter(pk__in=todo).update(is_active=False, sessions_valid_after=now)
    return todo, {"is_active": False, "sessions_ended": True}


def _course(params):
    from api.courses.models import Course

    course = Course.objects.filter(pk=params["course_id"], status="published").first()
    if course is None:
        raise BulkRefused("Published course not found.", 404)
    return course


def _do_enrol(actor, users, skipped, params, now):
    from api.courses.models import CourseEnrollment

    course = _course(params)
    existing = {e.user_id: e for e in CourseEnrollment.objects.filter(course=course, user_id__in=users)}
    done, kept, inactive = [], 0, 0
    for u in users.values():
        if not u.is_active:
            inactive += 1
            continue
        e = existing.get(u.pk)
        if e is None:
            CourseEnrollment.objects.create(user=u, course=course)
        elif e.status == "dropped":
            e.status = "active"
            e.save(update_fields=["status", "last_accessed_at"])
        else:
            kept += 1
            continue
        done.append(u.pk)
    skipped["already_enrolled"], skipped["inactive"] = kept, inactive
    return done, {"course_id": course.pk}


def _do_unenrol(actor, users, skipped, params, now):
    from api.courses.models import CourseEnrollment

    # Dropped, not deleted: progress and certificates stay.
    rows = CourseEnrollment.objects.filter(course_id=params["course_id"], user_id__in=users, status="active")
    gone = list(rows.values_list("user_id", flat=True))
    rows.update(status="dropped")
    skipped["not_enrolled"] = len(users) - len(gone)
    return gone, {"course_id": params["course_id"], "status": "dropped"}


def _do_grant(actor, users, skipped, params, now):
    key = params["key"]
    have = set(FeatureGrant.objects.filter(key=key, user_id__in=users).active(now).values_list("user_id", flat=True))
    todo = [u for u in users.values() if u.pk not in have and u.is_active and u.pk != actor.pk]
    skipped["grant_exists"] = len(have)
    skipped["not_allowed"] = len(users) - len(have) - len(todo)
    FeatureGrant.objects.bulk_create([
        FeatureGrant(user=u, key=key, reason=params["reason"], expires_at=now + timedelta(days=params["days"]),
                     granted_by=actor) for u in todo])
    return [u.pk for u in todo], {"key": key, "days": params["days"]}


def _do_revoke(actor, users, skipped, params, now):
    rows = FeatureGrant.objects.filter(key=params["key"], user_id__in=users).active(now)
    gone = list(rows.values_list("user_id", flat=True))
    rows.update(revoked_at=now, revoked_by=actor)
    skipped["no_active_grant"] = len(users) - len(gone)
    return gone, {"key": params["key"]}


# ------------------------------------------------------------------ export

def safe_cell(value):
    """Stop spreadsheet formulas: a cell that starts with = + - @ (or tab, CR, LF; also after spaces)."""
    text = "" if value is None else str(value)
    return "'" + text if text.lstrip(" ")[:1] in FORMULA_START or text[:1] in FORMULA_START else text


def _export_users(payload):
    User = get_user_model()
    if "user_ids" in payload:
        qs = User.objects.filter(pk__in=payload["user_ids"])
    else:
        f = payload.get("filter") or {}
        qs = User.objects.all()
        if f.get("tag_id"):
            qs = qs.filter(tag_links__tag_id=f["tag_id"])
        if f.get("search"):
            s = f["search"]
            qs = qs.filter(Q(email__icontains=s) | Q(first_name__icontains=s) | Q(last_name__icontains=s))
        if f.get("is_active") is not None:
            qs = qs.filter(is_active=f["is_active"])
    return qs.order_by("pk")


def request_export(actor, body, fmt, reason, request=None):
    """Open the approval request for an export. Nothing is read or written until it is approved."""
    if fmt not in ("csv", "xlsx"):
        raise BulkRefused("format must be csv or xlsx.")
    reason = clean_reason(reason)
    payload = {"type": EXPORT_TYPE, "format": fmt, "contains_pii": True}
    if body.get("user_ids") is not None:
        payload["user_ids"] = clean_ids(body["user_ids"])
    else:
        f = body.get("filter") if isinstance(body.get("filter"), dict) else {}
        search = f.get("search")
        if search is not None and (not isinstance(search, str) or len(search) > 100):
            raise BulkRefused("search must be text of at most 100 characters.")
        tag_id = f.get("tag_id")
        if tag_id is not None:
            tag_id = _int(f, "tag_id")
        active = f.get("is_active")
        if active is not None and not isinstance(active, bool):
            raise BulkRefused("is_active must be true or false.")
        payload["filter"] = {k: v for k, v in
                             {"tag_id": tag_id, "search": (search or "").strip() or None, "is_active": active}.items()
                             if v is not None}
        if not payload["filter"]:
            raise BulkRefused("Send user_ids or at least one filter.")
    qs = _export_users(payload)
    payload["count"] = qs.count()
    if payload["count"] == 0:
        raise BulkRefused("No users match.")
    if payload["count"] > export_max_rows():
        raise BulkRefused(
            f"{payload['count']} users match. An export may hold at most {export_max_rows()} rows. Narrow the filter.")
    # Freeze the set now. The approval is small (16 KB), so it keeps the count and a hash of the
    # ids. The file is built only if the same filter still gives exactly these ids.
    payload["ids_sha256"] = _ids_hash(list(qs.values_list("pk", flat=True)))
    # Always approval: the file holds personal data (requires_approval is True for contains_pii).
    return approvals.request("export", payload, actor, reason)


def _tags_by_user(user_ids):
    out = {}
    links = UserTagLink.objects.filter(user_id__in=user_ids).values_list("user_id", "tag__name")
    for uid, name in links:
        out.setdefault(uid, []).append(name)
    return out


def _rows(users):
    users = list(users)
    tags = _tags_by_user([u.pk for u in users])
    for u in users:
        yield [u.pk, u.email, u.first_name, u.last_name, u.is_active,
               u.date_joined.isoformat() if u.date_joined else "",
               u.last_login.isoformat() if u.last_login else "", ";".join(sorted(tags.get(u.pk, [])))]


def watermark_text(actor, req, when):
    """Last row of an export file: who pulled it, under which approval, when. User id only, no email."""
    return f"exported by user {actor.pk} under approval {req.pk} at {when.isoformat()}"


def build_csv(users, watermark=None):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(EXPORT_COLUMNS)
    for row in _rows(users):
        w.writerow([safe_cell(v) for v in row])
    if watermark:
        w.writerow([safe_cell(watermark)])
    return out.getvalue().encode("utf-8-sig")


STREAM_CHUNK = 500


def csv_stream(users, watermark=None):
    """Same bytes as build_csv, produced in chunks of STREAM_CHUNK users (one tag query per chunk)."""
    def line(cells):
        out = io.StringIO()
        csv.writer(out).writerow([safe_cell(v) for v in cells])
        return out.getvalue().encode("utf-8")

    yield b"\xef\xbb\xbf" + line(EXPORT_COLUMNS)
    for i in range(0, len(users), STREAM_CHUNK):
        for row in _rows(users[i:i + STREAM_CHUNK]):
            yield line(row)
    if watermark:
        yield line([watermark])


def _xml_text(value):
    return xml_escape(_XML_BAD.sub("", value))


def build_xlsx(users, watermark=None):
    """A minimal workbook with zipfile only. Text is stored as inline strings, never as formulas."""
    def cell(ref, v):
        if isinstance(v, bool):
            return f'<c r="{ref}" t="inlineStr"><is><t>{"true" if v else "false"}</t></is></c>'
        if isinstance(v, int):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{_xml_text(safe_cell(v))}</t></is></c>'

    rows = [list(EXPORT_COLUMNS)] + list(_rows(users)) + ([[watermark]] if watermark else [])
    body = "".join(
        f'<row r="{i}">' + "".join(cell(f"{chr(65 + j)}{i}", v) for j, v in enumerate(r)) + "</row>"
        for i, r in enumerate(rows, 1))
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             f"<sheetData>{body}</sheetData></worksheet>")
    parts = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>"),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Users" sheetId="1" r:id="rId1"/></sheets></workbook>'),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            "</Relationships>"),
        "xl/worksheets/sheet1.xml": sheet,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in parts.items():
            zf.writestr(name, text)
    return buf.getvalue()


LINK_SALT = "users-export-link"


def link_ttl_seconds():
    return int(getattr(settings, "USERS_EXPORT_LINK_SECONDS", 300))


def _check_ready(req, actor):
    p = (req.payload or {}) if req else {}
    if req is None or p.get("type") != EXPORT_TYPE or req.requested_by_id != actor.pk:
        raise BulkRefused("No matching export request.", 404)
    if req.status != "approved":
        raise BulkRefused(f"This request is {req.status}.", 409)
    if req.decided_by_id is None or req.decided_by_id == actor.pk:
        raise BulkRefused("A different person must approve this.", 409)
    _check_fresh(req, timezone.now())
    return p


def export_link(actor, approval_id):
    """A signed token for one approved export: bound to the approval and the requester, valid a few minutes.
    Nothing is read or marked here; the file is built, audited and marked executed when the link is used."""
    from django.core import signing

    req = ApprovalRequest.objects.filter(pk=approval_id, kind="export").first()
    _check_ready(req, actor)
    token = signing.dumps({"a": req.pk, "u": actor.pk}, salt=LINK_SALT)
    return token, link_ttl_seconds()


def _check_token(actor, approval_id, token):
    from django.core import signing

    try:
        data = signing.loads(token or "", salt=LINK_SALT, max_age=link_ttl_seconds())
    except signing.BadSignature:  # includes SignatureExpired
        raise BulkRefused("This download link is missing, wrong or expired. Ask for a new link.", 403)
    if data.get("a") != approval_id or data.get("u") != actor.pk:
        raise BulkRefused("This download link is not for you or not for this export.", 403)


def download_export(actor, approval_id, token=None, request=None):
    """Build the file for an approved export behind a valid signed link.
    Returns (bytes or an iterator of bytes, content_type, filename). Runs once."""
    _check_token(actor, approval_id, token)
    with transaction.atomic():
        req = ApprovalRequest.objects.select_for_update().filter(pk=approval_id, kind="export").first()
        p = _check_ready(req, actor)
        if p.get("count", 0) > export_max_rows():
            raise BulkRefused(f"An export may hold at most {export_max_rows()} rows.")
        users = list(_export_users(p))
        if len(users) != p.get("count") or _ids_hash([u.pk for u in users]) != p.get("ids_sha256"):
            raise BulkRefused("The list changed after it was approved. Ask again.", 409)
        fmt = p["format"]
        mark = watermark_text(actor, req, timezone.now())
        data = csv_stream(users, mark) if fmt == "csv" else build_xlsx(users, mark)
        record(actor, "bulk_export", "User", object_id="bulk", object_repr=f"{len(users)} users",
               changes={"rows": len(users), "format": fmt, "columns": list(EXPORT_COLUMNS)},
               reason=req.reason, request=request, approval_id=str(req.pk))
        approvals.mark_executed(req, actor)
    ctype = "text/csv; charset=utf-8" if fmt == "csv" else \
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return data, ctype, f"users-export-{req.pk}.{fmt}"
