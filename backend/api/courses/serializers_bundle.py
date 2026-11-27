"""
Serializers for Course Bundle model
"""
from rest_framework import serializers
from .models import CourseBundle, Course, CourseEnrollment
from django.contrib.auth import get_user_model


def course_is_paid(course):
    """Same rule as single-course enrol (views.py)."""
    return course.pricing_type != "free" and course.price > 0


def bundle_is_paid(bundle, courses=None):
    """A bundle is paid if its own price is above 0 or any course in it is paid."""
    if bundle.price is not None and bundle.price > 0:
        return True
    return any(course_is_paid(c) for c in (courses if courses is not None else bundle.courses.all()))


class BundleCourseSerializer(serializers.ModelSerializer):
    """Minimal course info for bundle display"""
    is_enrolled = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()
    is_paid = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'thumbnail', 'difficulty',
            'duration_hours', 'total_cards', 'is_enrolled', 'user_progress',
            'is_paid'
        ]

    def get_is_paid(self, obj):
        return course_is_paid(obj)

    def get_is_enrolled(self, obj):
        user = self.context.get('request')
        if user:
            user = user.user
        if not user or not user.is_authenticated:
            return False
        return CourseEnrollment.objects.filter(user=user, course=obj).exists()

    def get_user_progress(self, obj):
        user = self.context.get('request')
        if user:
            user = user.user
        if not user or not user.is_authenticated:
            return 0
        enrollment = CourseEnrollment.objects.filter(user=user, course=obj).first()
        if enrollment:
            return enrollment.progress_percentage
        return 0


class CourseBundleSerializer(serializers.ModelSerializer):
    """Serializer for Course Bundles"""
    courses = BundleCourseSerializer(many=True, read_only=True)
    course_count = serializers.SerializerMethodField()
    enrolled_count = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()
    is_paid = serializers.SerializerMethodField()

    class Meta:
        model = CourseBundle
        fields = [
            'id', 'title', 'title_ar', 'description', 'description_ar',
            'domain', 'domain_ar', 'courses', 'course_count', 'skill_level',
            'learning_goal', 'learning_outcomes', 'learning_outcomes_ar',
            'estimated_hours', 'is_active', 'created_at', 'enrolled_count',
            'is_enrolled', 'user_progress', 'is_official', 'is_paid'
        ]

    def get_is_paid(self, obj):
        return bundle_is_paid(obj)

    def get_course_count(self, obj):
        return obj.courses.count()

    def get_enrolled_count(self, obj):
        user = self.context.get('request')
        if user:
            user = user.user
        if not user or not user.is_authenticated:
            return 0
        return CourseEnrollment.objects.filter(
            user=user,
            course__in=obj.courses.all(),
            status='active'
        ).count()

    def get_is_enrolled(self, obj):
        user = self.context.get('request')
        if user:
            user = user.user
        if not user or not user.is_authenticated:
            return False
        return CourseEnrollment.objects.filter(
            user=user,
            course__in=obj.courses.all()
        ).exists()

    def get_user_progress(self, obj):
        user = self.context.get('request')
        if user:
            user = user.user
        if not user or not user.is_authenticated:
            return 0
        course_count = obj.courses.count()
        if course_count == 0:
            return 0
        enrolled = CourseEnrollment.objects.filter(
            user=user,
            course__in=obj.courses.all()
        )
        if not enrolled.exists():
            return 0
        total_progress = sum(e.progress_percentage for e in enrolled)
        return round(total_progress / course_count)


class CourseBundleAdminSerializer(serializers.ModelSerializer):
    """Admin serializer for Course Bundles with full CRUD fields."""

    course_count = serializers.SerializerMethodField()
    user_email = serializers.EmailField(source='user.email', read_only=True, default=None)

    class Meta:
        model = CourseBundle
        fields = [
            'id', 'title', 'title_ar', 'description', 'description_ar',
            'user', 'user_email', 'courses', 'course_count',
            'is_official', 'domain', 'domain_ar', 'skill_level',
            'learning_goal', 'learning_outcomes', 'learning_outcomes_ar',
            'estimated_hours', 'pricing_type', 'price', 'currency',
            'is_active', 'show_on_landing', 'created_at',
        ]
        read_only_fields = ['created_at']

    def get_course_count(self, obj):
        return obj.courses.count()
