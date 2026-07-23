from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status as http_status
from django.db import connection
from django.core.cache import cache
from django.utils import timezone
from django.db.models import Sum, Count
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


@api_view(["GET"])
@permission_classes([AllowAny])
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
        status["database"] = f"error: {str(e)}"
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
        status["cache"] = f"error: {str(e)}"
        # Cache failure is not critical, just degraded
        if status["status"] == "healthy":
            status["status"] = "degraded"

    # Return appropriate HTTP status code
    http_status = 200 if status["status"] == "healthy" else 503

    return Response(status, status=http_status)


@api_view(["POST"])
@permission_classes([AllowAny])
def contact_form(request):
    """Handle contact form submissions."""
    name = request.data.get('name', '').strip()
    email = request.data.get('email', '').strip()
    subject = request.data.get('subject', '').strip()
    message = request.data.get('message', '').strip()

    if not all([name, email, message]):
        return Response(
            {'error': 'Name, email, and message are required.'},
            status=http_status.HTTP_400_BAD_REQUEST
        )

    try:
        send_mail(
            subject=f"[E-USAM Contact] {subject or 'No Subject'}",
            message=f"From: {name} <{email}>\n\n{message}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.DEFAULT_FROM_EMAIL],
            fail_silently=True,
        )
    except Exception as e:
        logger.warning(f"Contact form email failed: {e}")

    return Response({'status': 'Message received successfully.'})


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
