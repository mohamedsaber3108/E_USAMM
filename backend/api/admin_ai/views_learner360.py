"""P20-A1 T5: GET /api/v1/admin/users/<id>/360/ - one read-only page of facts about a learner.

Staff only. Answers 404 to staff while LEARNER_360_ENABLED is off (anonymous and learners get
401/403 first, from the permission check). Only fields staff already see in the user,
payments, timeline, notes and grants screens: no password data, no provider references, no
tokens, no learner free text.
"""

from django.conf import settings
from django.http import Http404
from django.utils import timezone
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FeatureGrant, UserNote
from .views_users import TIMELINE_LIMIT, _grant_json, _note_json, _target, build_timeline

LIST_LIMIT = 100
WEAK_CONCEPTS = 5


def is_enabled():
    return bool(getattr(settings, "LEARNER_360_ENABLED", False))


def _iso(value):
    return value.isoformat() if value else None


class AdminLearner360View(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, user_id):
        if not is_enabled():
            raise Http404
        from api.analytics.models import LearnerDailyPresence
        from api.billing.models import UserPackage
        from api.courses.models import CourseEnrollment
        from api.learning.models import ConceptMastery
        from api.payments.models import Order
        from api.users.models import UserProfile

        target = _target(user_id)
        now = timezone.now()
        profile = UserProfile.objects.filter(user=target).first()

        packages = UserPackage.objects.filter(user=target).select_related("package")[:LIST_LIMIT]
        orders = Order.objects.filter(user=target).select_related("course")[:LIST_LIMIT]
        enrols = CourseEnrollment.objects.filter(user=target).select_related("course")[:LIST_LIMIT]
        mastery = ConceptMastery.objects.filter(user=target)
        mastered = list(mastery.order_by("p_mastery", "pk").select_related("concept")[:WEAK_CONCEPTS])
        presence = LearnerDailyPresence.objects.filter(user=target)[:7]
        notes = UserNote.objects.filter(user=target).select_related("author")[:LIST_LIMIT]
        grants = FeatureGrant.objects.filter(user=target).select_related("granted_by")[:LIST_LIMIT]

        from services import at_risk

        extra = {"at_risk": at_risk.score(target, now)} if at_risk.enabled() else {}  # P20-A1 T10, flag off: no key
        return Response({
            **extra,
            "user_id": target.pk,
            "profile": {
                "email": target.email,
                "first_name": target.first_name,
                "last_name": target.last_name,
                "is_active": target.is_active,
                "date_joined": _iso(target.date_joined),
                "last_login": _iso(target.last_login),
                "language": profile.language if profile else None,
                "skill_level": (profile.skill_level or None) if profile else None,
            },
            "packages": [
                {"id": p.id, "package": p.package.name, "package_id": p.package_id, "status": p.status,
                 "source": p.source, "starts_at": _iso(p.starts_at), "ends_at": _iso(p.ends_at)}
                for p in packages
            ],
            "purchases": [
                {"id": o.id, "reference": o.reference, "item_type": o.item_type, "status": o.status,
                 "amount": str(o.amount), "currency": o.currency, "course": getattr(o.course, "title", None),
                 "created_at": _iso(o.created_at), "paid_at": _iso(o.paid_at)}
                for o in orders
            ],
            "enrolments": [
                {"course_id": e.course_id, "course": e.course.title, "status": e.status,
                 "progress_percentage": str(e.progress_percentage), "enrolled_at": _iso(e.enrolled_at),
                 "last_accessed_at": _iso(e.last_accessed_at), "completed_at": _iso(e.completed_at)}
                for e in enrols
            ],
            "streak": {
                "current": profile.current_streak if profile else 0,
                "longest": profile.longest_streak if profile else 0,
                "last_activity_date": _iso(profile.last_activity_date) if profile else None,
            },
            "mastery": {
                "concepts_tracked": mastery.count(),
                "weakest": [
                    {"concept": m.concept.name_en, "p_mastery": round(m.p_mastery, 3), "attempts": m.attempts,
                     "misconception_flag": m.misconception_flag}
                    for m in mastered
                ],
            },
            "presence_last_days": [
                {"date": p.date.isoformat(), "minutes": p.minutes, "sessions": p.sessions} for p in presence
            ],
            "timeline": build_timeline(target),
            "timeline_limit": TIMELINE_LIMIT,
            "notes": [_note_json(n) for n in notes],
            "grants": [_grant_json(g, now) for g in grants],
        })
