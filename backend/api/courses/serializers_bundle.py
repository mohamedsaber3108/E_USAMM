"""
Serializers for Course Bundle model
"""
from rest_framework import serializers
from .models import CourseBundle, Course


class BundleCourseSerializer(serializers.ModelSerializer):
    """Minimal course info for bundle display"""

    class Meta:
        model = Course
        fields = ['id', 'title', 'slug', 'thumbnail', 'difficulty', 'duration_hours', 'total_cards']


class CourseBundleSerializer(serializers.ModelSerializer):
    """Serializer for Course Bundles"""
    courses = BundleCourseSerializer(many=True, read_only=True)
    course_count = serializers.SerializerMethodField()
    enrolled_count = serializers.SerializerMethodField()

    class Meta:
        model = CourseBundle
        fields = [
            'id', 'title', 'title_ar', 'description', 'description_ar',
            'courses', 'course_count', 'skill_level', 'learning_goal',
            'is_active', 'created_at', 'enrolled_count'
        ]

    def get_course_count(self, obj):
        """Total courses in bundle"""
        return obj.courses.count()

    def get_enrolled_count(self, obj):
        """How many courses user is enrolled in"""
        from .models import CourseEnrollment
        user = self.context.get('request').user if self.context.get('request') else None
        if not user or not user.is_authenticated:
            return 0
        return CourseEnrollment.objects.filter(
            user=user,
            course__in=obj.courses.all(),
            status='active'
        ).count()
