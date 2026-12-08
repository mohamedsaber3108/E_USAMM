"""Row status for a people import: new / existing / duplicate / invalid (P24-A1 T4).

classify() works on plain dicts ({"row_no", "reasons", "normalized"}) so the preview
(nothing saved) and the saved batch use one rule. Existing means the person is already
a user or a contact: matched by email first, then by phone (phone is kept on contacts only).
"""
from django.contrib.auth import get_user_model
from django.db.models.functions import Lower

from .models import Contact


def _lookups(items):
    emails = {i["normalized"].get("email") for i in items if not i["reasons"]} - {"", None}
    phones = {i["normalized"].get("phone") for i in items if not i["reasons"]} - {"", None}
    User = get_user_model()
    users = dict(
        User.objects.annotate(le=Lower("email")).filter(le__in=emails).values_list("le", "pk")
    ) if emails else {}
    c_email, c_phone = {}, {}
    if emails:
        for pk, e in Contact.objects.filter(email__in=emails).values_list("pk", "email"):
            c_email[e.lower()] = pk
    if phones:
        for pk, p in Contact.objects.filter(phone__in=phones).values_list("pk", "phone"):
            c_phone[p] = pk
    return users, c_email, c_phone


def classify(items):
    """Set status, duplicate_of and existing on every item. Returns the counts dict."""
    users, c_email, c_phone = _lookups(items)
    seen_email, seen_phone = {}, {}
    counts = {"total": len(items), "new": 0, "existing": 0, "duplicate": 0, "invalid": 0}
    for it in items:
        n = it["normalized"]
        email, phone = n.get("email") or "", n.get("phone") or ""
        it["duplicate_of"], it["existing"] = None, {}
        if it["reasons"]:
            it["status"] = "invalid"
        else:
            dup = seen_email.get(email) if email else None
            if dup is None and phone:
                dup = seen_phone.get(phone)
            if dup is not None:
                it["status"], it["duplicate_of"] = "duplicate", dup
            else:
                if email:
                    seen_email[email] = it["row_no"]
                if phone:
                    seen_phone[phone] = it["row_no"]
                if email and email in users:
                    it["existing"] = {"kind": "user", "id": users[email], "by": "email"}
                elif email and email in c_email:
                    it["existing"] = {"kind": "contact", "id": c_email[email], "by": "email"}
                elif phone and phone in c_phone:
                    it["existing"] = {"kind": "contact", "id": c_phone[phone], "by": "phone"}
                it["status"] = "existing" if it["existing"] else "new"
        counts[it["status"]] += 1
    return counts
