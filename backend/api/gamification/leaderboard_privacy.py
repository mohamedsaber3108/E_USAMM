"""
Privacy helpers shared by every learner-facing leaderboard.

Rules (release 1.1 privacy hotfix):
- Other learners are shown by display name only (the profile's first name).
- An empty name becomes "Learner #<rank>" (AR: "متعلم رقم <rank>").
- No user id, username, or any part of an email goes to a learner.
- A learner who set leaderboard_opt_out is hidden from everyone else.
"""

from django.db.models import Q

FALLBACK_EN = "Learner #{rank}"
FALLBACK_AR = "متعلم رقم {rank}"


def request_language(request) -> str:
    """'ar' or 'en'. The viewer's profile language wins, then Accept-Language."""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        profile = getattr(user, "profile", None)
        lang = getattr(profile, "language", "") if profile else ""
        if lang in ("ar", "en"):
            return lang
    header = (request.META.get("HTTP_ACCEPT_LANGUAGE") or "").strip().lower()
    return "ar" if header.startswith("ar") else "en"


MAX_NAME_LENGTH = 40
_PHONE_MIN_DIGITS = 7
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def _looks_private(name: str, user) -> bool:
    """True if the name could be an email, a link, a phone number or the email prefix."""
    if "@" in name or "://" in name:
        return True
    digits = sum(ch.isdigit() for ch in name.translate(_ARABIC_DIGITS))
    if digits >= _PHONE_MIN_DIGITS:
        return True
    # Social sign-up stores the email prefix as first_name; do not show it.
    email = (getattr(user, "email", "") or "").strip().lower()
    prefix = email.split("@", 1)[0]
    return bool(prefix) and name.lower() == prefix


def display_name(user, rank: int, lang: str = "en") -> str:
    """Public name: first name, else a localized 'Learner #rank'.

    Falls back when the name holds @, ://, 7+ digits, or equals the email prefix.
    Longer names are cut to MAX_NAME_LENGTH.
    """
    name = (getattr(user, "first_name", "") or "").strip()
    if name and not _looks_private(name, user):
        return name[:MAX_NAME_LENGTH].strip()
    template = FALLBACK_AR if lang == "ar" else FALLBACK_EN
    return template.format(rank=rank)


def is_staff_viewer(request) -> bool:
    user = getattr(request, "user", None)
    return bool(user is not None and user.is_authenticated and user.is_staff)


def visible_to_others(field: str = "user") -> Q:
    """Q that keeps only learners who have NOT opted out."""
    return ~Q(**{f"{field}__profile__leaderboard_opt_out": True})
