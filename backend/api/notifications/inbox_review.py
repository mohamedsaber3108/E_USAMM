"""C6: staff review of inbox AI drafts. Rules only, no view code.

Review state (InboxMessage.review_state): new, drafted, approved, rejected, sent.
  new -> drafted (draft written or staff text saved) -> approved | rejected.  An approved or sent
  draft cannot be edited (409). "sent" is reserved: approving never sends by itself. It hands the text to
  the outbox, which applies its own send mode, never-auto, pause and opt-out rules.
Never-auto categories (and crisis, deletion, legal: the urgent ones) have no draft, cannot be edited into a
draft, and cannot be approved. They are human reply only.

shortcut: review_state is never moved to "sent" here, because the outbox row is released by its own job.
Move it when an inbox reply row is released and the outbox reports sent.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.utils.html import escape

from . import inbox_draft, outbox
from .inbox_classify import classify, is_never_auto
from .models_inbox import InboxMessage

URGENT = inbox_draft.URGENT
DRAFT_LIMIT = inbox_draft.REPLY_LIMIT + 200
REASON_LIMIT = 300
CLASSIFY_BATCH = 200


class ReviewError(Exception):
    def __init__(self, code, en, ar, http=409):
        super().__init__(code)
        self.code, self.en, self.ar, self.http = code, en, ar, http


def ai_enabled():
    return getattr(settings, "INBOX_AI_DRAFT_ENABLED", False) is True


def sla_hours():
    try:
        return max(int(getattr(settings, "INBOX_SLA_HOURS", 24)), 1)
    except (TypeError, ValueError):
        return 24


def effective_sla(m):
    return m.sla_due_at or (m.received_at + timedelta(hours=sla_hours()))


def classify_pending():
    """Give unclassified rows a category (rules only, no model, no draft) so urgent mail can be pinned.
    Writes rows: call it only from a POST action, never from a GET. Returns the number of rows changed."""
    if not ai_enabled():
        return 0
    done = 0
    for m in InboxMessage.objects.filter(category="").order_by("-received_at")[:CLASSIFY_BATCH]:
        m.category = classify(m.subject, m.body_text) or "other"
        m.save(update_fields=["category"])
        done += 1
    return done


def mask_email(address):
    """a***@domain.com. Staff who are not superusers never see the full sender address."""
    local, sep, domain = str(address or "").partition("@")
    if not sep:
        return "***"
    return f"{local[:1]}***@{domain}"


def is_urgent(m):
    return m.category in URGENT


def is_human_only(m):
    return is_never_auto(m.category) or inbox_draft.is_human_only(m)


def _need_ai():
    if not ai_enabled():
        raise ReviewError("flag_off", "AI drafts are off.", "مسودات الذكاء الاصطناعي متوقفة.", 404)


def _check_open(m):
    if m.review_state in ("approved", "sent"):
        raise ReviewError("already_final", "This reply is already approved.", "تمت الموافقة على هذا الرد.")


def _reclassify(m):
    category = classify(m.subject, m.body_text) or "other"
    if m.category != category:
        m.category = category
        m.save(update_fields=["category"])


def edit(m, text, user):
    _need_ai()
    if m.review_state == "sent":
        raise ReviewError("already_final", "This reply is already sent and cannot be edited.",
                          "تم إرسال هذا الرد ولا يمكن تعديله.")
    if m.review_state == "approved":
        raise ReviewError("already_final", "This reply is approved and cannot be edited.",
                          "تمت الموافقة على هذا الرد ولا يمكن تعديله.")
    text = str(text or "").strip()
    if not text or len(text) > DRAFT_LIMIT:
        raise ReviewError("bad_text", "Write a reply of 1 to %d characters." % DRAFT_LIMIT,
                          "اكتب رداً من 1 إلى %d حرفاً." % DRAFT_LIMIT, 400)
    _reclassify(m)
    if is_human_only(m):
        raise ReviewError("human_only", "Human reply only: no draft for this mail.", "رد بشري فقط: لا مسودة لهذه الرسالة.")
    m.draft_text = text
    m.review_state = "drafted"
    m.approved_by, m.approved_at = None, None
    m.save(update_fields=["draft_text", "review_state", "approved_by", "approved_at"])
    inbox_draft.mark_edited(m)
    return {"op": "inbox_edit", "chars": len(text)}


def approve(m, user, request=None):
    _need_ai()
    if m.review_state != "drafted" or not m.draft_text:
        raise ReviewError("not_drafted", "Only a drafted reply can be approved.", "يمكن اعتماد رد مسودّ فقط.")
    _reclassify(m)
    if is_human_only(m):
        raise ReviewError("human_only", "Human reply only: this mail cannot be approved.", "رد بشري فقط: لا يمكن اعتماد هذه الرسالة.")
    m.review_state, m.approved_by, m.approved_at = "approved", user, timezone.now()
    m.save(update_fields=["review_state", "approved_by", "approved_at"])
    row = _hand_to_outbox(m, user)
    return {"op": "inbox_approve", "outbox_id": row.pk if row else None, "outbox_mode": row.mode if row else None}


def _hand_to_outbox(m, user):
    """Only for a verified linked learner whose address is the sender. The outbox decides if and when it sends."""
    u = m.user
    if m.link_state != "address" or u is None or not u.is_active or u.is_staff:
        return None
    if (m.sender_email or "").strip().lower() != (u.email or "").strip().lower():
        return None
    body = m.draft_text
    return outbox.enqueue(
        u, "inbox_reply", f"Re: {m.subject}"[:200], "<p>" + escape(body).replace("\n", "<br>") + "</p>", body,
        idempotency_key=f"inbox-reply:{m.pk}", requested_by=user,
    )


def reject(m, reason, user):
    _need_ai()
    _reclassify(m)
    if is_urgent(m):
        raise ReviewError("urgent_use_handled", "Urgent mail cannot be rejected. Use Mark handled.",
                          "لا يمكن رفض البريد العاجل. استخدم «تم التعامل».")
    reason = " ".join(str(reason or "").split())
    if not reason or len(reason) > REASON_LIMIT:
        raise ReviewError("bad_reason", "Give a reason of 1 to %d characters." % REASON_LIMIT,
                          "اذكر سبباً من 1 إلى %d حرفاً." % REASON_LIMIT, 400)
    if m.review_state not in ("new", "drafted"):
        raise ReviewError("not_rejectable", "Only a reply that is not approved can be rejected.",
                          "لا يمكن رفض رد تمت الموافقة عليه.")
    m.review_state, m.rejected_by, m.rejected_at, m.reject_reason = "rejected", user, timezone.now(), reason
    m.save(update_fields=["review_state", "rejected_by", "rejected_at", "reject_reason"])
    return {"op": "inbox_reject", "reason_chars": len(reason)}


def mark_handled(m):
    """Staff dealt with the mail themselves (urgent mail is human reply only). Sets the read state, not the review state."""
    m.status = "handled"
    m.save(update_fields=["status"])
    return {"op": "inbox_handled"}


def assign(m, assignee):
    """assignee: an active staff user, or None to clear."""
    m.assigned_to = assignee
    fields = ["assigned_to"]
    if assignee is not None and m.sla_due_at is None:
        m.sla_due_at = effective_sla(m)
        fields.append("sla_due_at")
    m.save(update_fields=fields)
    return {"op": "inbox_assign", "assigned_to": assignee.pk if assignee else None}


def draft(m, force=False):
    """Run the C5b draft. Never-auto mail gets no model call (inbox_draft guarantees it)."""
    _need_ai()
    if m.review_state in ("approved", "sent"):
        raise ReviewError("already_final", "This reply is already approved.", "تمت الموافقة على هذا الرد.")
    result = inbox_draft.draft_reply(m, force=bool(force))
    status = result.get("status")
    if status == "drafted":
        m.review_state = "drafted"
        m.rejected_by, m.rejected_at, m.reject_reason = None, None, ""
        m.save(update_fields=["review_state", "rejected_by", "rejected_at", "reject_reason"])
    elif status == "exists" and m.review_state in ("new", "rejected"):
        m.review_state = "drafted"
        m.save(update_fields=["review_state"])
    return {"op": "inbox_draft", **{k: v for k, v in result.items() if k in ("status", "category")}}, result
