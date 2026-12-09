from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status as http_status
from django.db import connection
from django.core.cache import cache
from django.utils import timezone
from django.db import models
from django.db.models import Sum, Count
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.conf import settings
from datetime import timedelta
import logging
import os

from .throttles import ContactFormThrottle

logger = logging.getLogger(__name__)

User = get_user_model()


def _read_git_sha_file():
    """Content of backend/.git_sha (written by deploy.sh and rollback.sh), or '' when unreadable."""
    try:
        with open(os.path.join(settings.BASE_DIR, ".git_sha")) as f:
            return f.read().strip()
    except OSError:
        return ""


# Read once, when the process starts. A restart that fails leaves the old process running,
# and it keeps showing the sha it started with.
_STARTUP_FILE_SHA = _read_git_sha_file()


def _deployed_commit():
    """Commit from backend/.git_sha (read at process start), else env GIT_SHA, else 'unknown'."""
    sha = _STARTUP_FILE_SHA or os.environ.get("GIT_SHA", "").strip()
    return sha[:7] if sha else "unknown"


def _migrations_pending():
    """True when any migration is unapplied (cached 60 s); None when it cannot be computed.
    Public route: only a boolean, never migration names or a count."""
    key = "health_migrations_pending"
    try:
        pending = cache.get(key)
        if pending is None:
            from django.db.migrations.executor import MigrationExecutor
            executor = MigrationExecutor(connection)
            # A gap (older migration unapplied while newer ones are recorded) is not in the plan
            # to the leaf nodes, so also compare every graph node with the applied set.
            pending = (
                len(executor.migration_plan(executor.loader.graph.leaf_nodes())) > 0
                or bool(set(executor.loader.graph.nodes) - set(executor.loader.applied_migrations))
            )
            cache.set(key, pending, 60)
        return pending
    except Exception as e:
        logger.warning("Health check: migration check failed: %s", e)
        return None


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([])  # Docker checks every 30 s from 127.0.0.1; the 100/day anon limit made it 429 (unhealthy).
def health_check(request):
    """
    Health check endpoint for Docker monitoring.
    Checks database and cache connectivity.
    """
    status = {
        "status": "healthy",
        "database": "unknown",
        "cache": "unknown",
        "timestamp": timezone.now().isoformat(),
    }

    # Check database connection
    try:
        connection.ensure_connection()
        status["database"] = "connected"
    except Exception as e:
        logger.warning("Health check: database error: %s", e)
        status["database"] = "error"
        status["status"] = "unhealthy"

    # Check Redis cache
    try:
        cache.set("health_check", "ok", 10)
        if cache.get("health_check") == "ok":
            status["cache"] = "connected"
        else:
            status["cache"] = "error: cache read/write mismatch"
            status["status"] = "degraded"
    except Exception as e:
        # Public, unthrottled route: the error text (it can name the Redis host or URL) stays in the log.
        logger.warning("Health check: cache error: %s", e)
        status["cache"] = "error"
        # Cache failure is not critical, just degraded
        if status["status"] == "healthy":
            status["status"] = "degraded"

    status["commit"] = _deployed_commit()
    status["migrations_pending"] = _migrations_pending()
    if status["migrations_pending"]:
        status["warnings"] = ["migrations_pending"]

    # Return appropriate HTTP status code
    http_status = 200 if status["status"] == "healthy" else 503

    return Response(status, status=http_status)


CONTACT_LIMITS = {"name": 100, "email": 254, "subject": 150, "message": 5000}


def _one_line(value):
    """Mail headers must be one line: drop CR/LF so a subject cannot add headers."""
    return " ".join(value.split())


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([ContactFormThrottle])
def contact_form(request):
    """Handle contact form submissions (public; per-IP throttle, EDU-SEC-11)."""
    if not hasattr(request.data, "get"):
        return Response({'error': 'Send the form as an object.'}, status=http_status.HTTP_400_BAD_REQUEST)

    def field(key):
        value = request.data.get(key, '')
        return value.strip() if isinstance(value, str) else ''

    name = _one_line(field('name'))
    email = field('email')
    subject = _one_line(field('subject'))
    message = field('message')

    if not all([name, email, message]):
        return Response(
            {'error': 'Name, email, and message are required.'},
            status=http_status.HTTP_400_BAD_REQUEST
        )
    too_long = [k for k, v in (("name", name), ("email", email), ("subject", subject), ("message", message)) if len(v) > CONTACT_LIMITS[k]]
    if too_long:
        return Response(
            {'error': 'Too long: ' + ', '.join(too_long) + '.'},
            status=http_status.HTTP_400_BAD_REQUEST
        )
    try:
        validate_email(email)
    except ValidationError:
        return Response({'error': 'Enter a valid email address.'}, status=http_status.HTTP_400_BAD_REQUEST)

    try:
        send_mail(
            subject=f"[E-USAM Contact] {subject or 'No Subject'}",
            message=f"From: {name} <{email}>\n\n{message}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.DEFAULT_FROM_EMAIL],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Contact form email failed")
        return Response(
            {'error': 'We could not send your message. Please try again later.'},
            status=http_status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response({'status': 'Message received successfully.'})


@api_view(["GET"])
@permission_classes([AllowAny])
def global_search(request):
    """
    Global search across courses, simulations, knowledge sources, and career goals.
    GET /api/v1/search/?q=term&type=all|courses|simulations|knowledge|careers&limit=10
    """
    query = request.query_params.get("q", "").strip()
    search_type = request.query_params.get("type", "all")
    try:
        limit = max(1, min(int(request.query_params.get("limit", 10)), 25))
    except (TypeError, ValueError):
        return Response({"error": "limit must be a whole number."}, status=http_status.HTTP_400_BAD_REQUEST)

    if not query or len(query) < 2:
        return Response({"results": [], "query": query, "total": 0})

    results = []

    if search_type in ("all", "courses"):
        from api.courses.models import Course
        courses = Course.objects.filter(
            status="published", is_internal=False
        ).filter(
            models.Q(title__icontains=query) |
            models.Q(title_ar__icontains=query) |
            models.Q(description__icontains=query) |
            models.Q(subtitle__icontains=query)
        )[:limit]
        for c in courses:
            results.append({
                "type": "course",
                "id": c.id,
                "title": c.title,
                "title_ar": c.title_ar or "",
                "subtitle": c.subtitle or "",
                "url": f"/courses/{c.slug}",
                "image": c.thumbnail.url if c.thumbnail else None,
                "meta": {"difficulty": c.difficulty, "duration": c.duration_hours},
            })

    if search_type in ("all", "simulations"):
        from api.simulations.models import SimulationTemplate
        sims = SimulationTemplate.objects.filter(
            is_active=True
        ).filter(
            models.Q(title__icontains=query) |
            models.Q(title_ar__icontains=query) |
            models.Q(description__icontains=query)
        )[:limit]
        for s in sims:
            results.append({
                "type": "simulation",
                "id": s.id,
                "title": s.title,
                "title_ar": getattr(s, "title_ar", "") or "",
                "subtitle": s.description[:100] if s.description else "",
                "url": f"/simulations/play/{s.slug}",
                "image": None,
                "meta": {"difficulty": s.difficulty, "domain": str(s.domain) if s.domain else ""},
            })

    if search_type in ("all", "knowledge"):
        from api.knowledge.models import KnowledgeSource
        sources = KnowledgeSource.objects.filter(
            is_active=True
        ).filter(
            models.Q(title__icontains=query) |
            models.Q(title_ar__icontains=query) |
            models.Q(authors__icontains=query) |
            models.Q(description__icontains=query)
        )[:limit]
        for src in sources:
            results.append({
                "type": "knowledge",
                "id": src.id,
                "title": src.title,
                "title_ar": src.title_ar or "",
                "subtitle": src.authors or src.publisher or "",
                "url": src.url or f"/knowledge",
                "image": None,
                "meta": {"source_type": src.source_type, "credibility": src.credibility},
            })

    if search_type in ("all", "careers"):
        from api.careers.models import CareerGoal
        goals = CareerGoal.objects.filter(
            active=True
        ).filter(
            models.Q(title__icontains=query) |
            models.Q(title_ar__icontains=query) |
            models.Q(description__icontains=query)
        )[:limit]
        for g in goals:
            results.append({
                "type": "career",
                "id": g.id,
                "title": g.title,
                "title_ar": getattr(g, "title_ar", "") or "",
                "subtitle": g.description[:100] if g.description else "",
                "url": f"/careers/{g.slug}",
                "image": None,
                "meta": {},
            })

    return Response({
        "results": results[:limit],
        "query": query,
        "total": len(results),
    })


def dashboard_callback(request, context):
    """
    Unfold admin dashboard callback.
    Provides KPI widgets for the admin homepage.
    """
    now = timezone.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # --- User Metrics ---
    total_users = User.objects.count()
    new_users_this_week = User.objects.filter(date_joined__gte=week_ago).count()
    active_today = User.objects.filter(last_login__gte=today_start).count()

    # --- Enrollment Metrics ---
    from api.courses.models import CourseEnrollment, Course, CourseRequest

    enrollments_this_month = CourseEnrollment.objects.filter(
        created_at__gte=month_start
    ).count()
    completions_this_month = CourseEnrollment.objects.filter(
        status="completed", updated_at__gte=month_start
    ).count()

    # --- AI Usage ---
    from api.core.models import AIUsageLog

    ai_requests_today = AIUsageLog.objects.filter(created_at__gte=today_start).count()
    ai_tokens_today = AIUsageLog.objects.filter(
        created_at__gte=today_start
    ).aggregate(total=Sum("total_tokens"))["total"] or 0

    # --- Top 5 Courses by Enrollment ---
    top_courses = (
        Course.objects.annotate(enroll_count=Count("enrollments"))
        .order_by("-enroll_count")[:5]
        .values_list("title", "enroll_count")
    )
    top_courses_list = [
        {"title": title, "enrollments": count} for title, count in top_courses
    ]

    # --- Course Generation Queue ---
    pending_requests = CourseRequest.objects.filter(status="pending").count()
    generating_requests = CourseRequest.objects.filter(status="generating").count()

    # --- Email Stats ---
    from api.notifications.models import EmailLog

    emails_sent_today = EmailLog.objects.filter(
        sent_at__gte=today_start, status="sent"
    ).count()
    emails_failed_today = EmailLog.objects.filter(
        sent_at__gte=today_start, status="failed"
    ).count()

    # --- Total Courses ---
    total_courses = Course.objects.filter(status="published").count()

    context.update({
        "kpi": [
            {"title": "Total Users", "value": total_users, "icon": "👥"},
            {"title": "New This Week", "value": new_users_this_week, "icon": "🆕"},
            {"title": "Active Today", "value": active_today, "icon": "🟢"},
            {"title": "Published Courses", "value": total_courses, "icon": "📚"},
            {"title": "Enrollments (Month)", "value": enrollments_this_month, "icon": "📝"},
            {"title": "Completions (Month)", "value": completions_this_month, "icon": "🎓"},
            {"title": "AI Requests Today", "value": ai_requests_today, "icon": "🤖"},
            {"title": "AI Tokens Today", "value": f"{ai_tokens_today:,}", "icon": "🔤"},
            {"title": "Emails Sent Today", "value": emails_sent_today, "icon": "📧"},
            {"title": "Emails Failed", "value": emails_failed_today, "icon": "❌"},
            {"title": "Pending Requests", "value": pending_requests, "icon": "⏳"},
            {"title": "Generating", "value": generating_requests, "icon": "⚙️"},
        ],
        "top_courses": top_courses_list,
    })

    return context
