"""
Analytics Service - Real-time Platform Statistics

Provides comprehensive analytics for:
- User metrics (total, active, enrollments)
- Course metrics (total, published, completion rates)
- AI generation statistics
- Platform growth trends
- Engagement metrics
"""

from typing import Dict, List
from django.db.models import Count, Avg, Q, F
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for generating platform analytics and statistics."""

    def get_platform_overview(self) -> Dict:
        """
        Get comprehensive platform overview statistics.

        Returns real-time metrics for admin dashboard.
        """
        from api.users.models import User
        from api.courses.models import Course, CourseEnrollment, CourseBundle
        from api.gamification.models import UserProgress

        # Time ranges
        now = timezone.now()
        last_7_days = now - timedelta(days=7)
        last_30_days = now - timedelta(days=30)

        # User Metrics
        total_users = User.objects.count()
        active_users = User.objects.filter(
            last_login__gte=last_7_days
        ).count()
        new_users_this_month = User.objects.filter(
            date_joined__gte=last_30_days
        ).count()

        # Course Metrics
        total_courses = Course.objects.count()
        published_courses = Course.objects.filter(status='published').count()
        draft_courses = Course.objects.filter(status='draft').count()

        # Enrollment Metrics
        total_enrollments = CourseEnrollment.objects.count()
        active_enrollments = CourseEnrollment.objects.filter(
            last_accessed__gte=last_7_days
        ).count()
        completed_enrollments = CourseEnrollment.objects.filter(
            completed=True
        ).count()

        # Calculate completion rate
        completion_rate = 0
        if total_enrollments > 0:
            completion_rate = (completed_enrollments / total_enrollments) * 100

        # Bundle Metrics
        total_bundles = CourseBundle.objects.count()
        active_bundles = CourseBundle.objects.filter(is_active=True).count()

        # Average course rating
        avg_rating = Course.objects.filter(
            average_rating__gt=0
        ).aggregate(avg=Avg('average_rating'))['avg'] or 0

        # Total cards across all courses
        total_cards = Course.objects.aggregate(
            total=Count('cards')
        )['total'] or 0

        return {
            'users': {
                'total': total_users,
                'active_7_days': active_users,
                'new_this_month': new_users_this_month,
                'growth_rate': self._calculate_growth_rate(User, last_30_days)
            },
            'courses': {
                'total': total_courses,
                'published': published_courses,
                'draft': draft_courses,
                'avg_rating': round(avg_rating, 2),
                'total_cards': total_cards
            },
            'enrollments': {
                'total': total_enrollments,
                'active': active_enrollments,
                'completed': completed_enrollments,
                'completion_rate': round(completion_rate, 2)
            },
            'bundles': {
                'total': total_bundles,
                'active': active_bundles
            },
            'timestamp': now.isoformat()
        }

    def get_course_statistics(self, limit: int = 10) -> Dict:
        """Get top courses by various metrics."""
        from api.courses.models import Course

        # Top courses by enrollment
        top_by_enrollment = Course.objects.filter(
            status='published'
        ).annotate(
            enrollment_count=Count('enrollments')
        ).order_by('-enrollment_count')[:limit]

        # Top courses by rating
        top_by_rating = Course.objects.filter(
            status='published',
            average_rating__gt=0
        ).order_by('-average_rating', '-total_reviews')[:limit]

        # Recent courses
        recent_courses = Course.objects.order_by('-created_at')[:limit]

        return {
            'top_by_enrollment': [
                {
                    'id': c.id,
                    'title': c.title,
                    'enrollments': c.enrollment_count,
                    'rating': c.average_rating,
                    'cards': c.total_cards
                }
                for c in top_by_enrollment
            ],
            'top_by_rating': [
                {
                    'id': c.id,
                    'title': c.title,
                    'rating': c.average_rating,
                    'reviews': c.total_reviews,
                    'enrollments': c.enrollments.count()
                }
                for c in top_by_rating
            ],
            'recent': [
                {
                    'id': c.id,
                    'title': c.title,
                    'status': c.status,
                    'created': c.created_at.isoformat(),
                    'cards': c.total_cards
                }
                for c in recent_courses
            ]
        }

    def get_ai_generation_stats(self) -> Dict:
        """Get AI course generation statistics."""
        from api.courses.models import Course
        from django.db.models import Count, Sum
        from datetime import datetime, timedelta

        # Assume AI-generated courses have specific instructor or created recently
        last_30_days = timezone.now() - timedelta(days=30)

        ai_courses = Course.objects.filter(
            created_at__gte=last_30_days
        )

        total_ai_courses = ai_courses.count()
        total_cards_generated = ai_courses.aggregate(
            total=Sum('total_cards')
        )['total'] or 0

        # Cards by type distribution
        from api.courses.models import Card
        card_type_distribution = Card.objects.filter(
            course__in=ai_courses
        ).values('card_type').annotate(count=Count('id'))

        return {
            'total_ai_courses': total_ai_courses,
            'total_cards_generated': total_cards_generated,
            'avg_cards_per_course': round(total_cards_generated / total_ai_courses, 2) if total_ai_courses > 0 else 0,
            'card_type_distribution': {
                item['card_type']: item['count']
                for item in card_type_distribution
            },
            'generation_trend': self._get_generation_trend(ai_courses)
        }

    def get_engagement_metrics(self) -> Dict:
        """Get user engagement metrics."""
        from api.courses.models import CourseEnrollment, CardProgress
        from django.db.models import Avg

        # Average cards completed per enrollment
        avg_cards_completed = CardProgress.objects.filter(
            completed=True
        ).values('enrollment').annotate(
            count=Count('id')
        ).aggregate(avg=Avg('count'))['avg'] or 0

        # Active learning sessions (last 7 days)
        last_7_days = timezone.now() - timedelta(days=7)
        active_sessions = CourseEnrollment.objects.filter(
            last_accessed__gte=last_7_days
        ).count()

        return {
            'avg_cards_per_enrollment': round(avg_cards_completed, 2),
            'active_sessions_7_days': active_sessions,
            'engagement_score': self._calculate_engagement_score()
        }

    def _calculate_growth_rate(self, model, since_date) -> float:
        """Calculate growth rate for a model."""
        total = model.objects.count()

        # Check which date field exists
        if total > 0:
            first_obj = model.objects.first()
            if hasattr(first_obj, 'date_joined'):
                new_count = model.objects.filter(date_joined__gte=since_date).count()
            elif hasattr(first_obj, 'created_at'):
                new_count = model.objects.filter(created_at__gte=since_date).count()
            else:
                return 0
        else:
            return 0

        if total == 0:
            return 0

        return round((new_count / total) * 100, 2)

    def _get_generation_trend(self, queryset) -> List[Dict]:
        """Get daily generation trend for last 7 days."""
        from django.db.models.functions import TruncDate

        trend = queryset.annotate(
            date=TruncDate('created_at')
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')

        return [
            {
                'date': item['date'].isoformat(),
                'count': item['count']
            }
            for item in trend
        ]

    def _calculate_engagement_score(self) -> float:
        """Calculate overall platform engagement score (0-100)."""
        from api.courses.models import CourseEnrollment, CardProgress

        # Factors: active enrollments, card completion rate, session frequency
        total_enrollments = CourseEnrollment.objects.count()
        if total_enrollments == 0:
            return 0

        last_7_days = timezone.now() - timedelta(days=7)
        active_enrollments = CourseEnrollment.objects.filter(
            last_accessed__gte=last_7_days
        ).count()

        # Active rate (0-50 points)
        active_rate = (active_enrollments / total_enrollments) * 50

        # Completion rate (0-50 points)
        completed = CourseEnrollment.objects.filter(completed=True).count()
        completion_rate = (completed / total_enrollments) * 50

        return round(active_rate + completion_rate, 2)


# Singleton instance
_analytics_service = None


def get_analytics_service() -> AnalyticsService:
    """Get or create analytics service instance."""
    global _analytics_service
    if _analytics_service is None:
        _analytics_service = AnalyticsService()
    return _analytics_service
