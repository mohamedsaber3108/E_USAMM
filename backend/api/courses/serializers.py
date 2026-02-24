from rest_framework import serializers
from .models import (
    Course, CourseCategory, Card, CourseEnrollment,
    CardProgress, CourseReview, CourseMedia
)


class CourseCategorySerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()
    course_count = serializers.SerializerMethodField()

    class Meta:
        model = CourseCategory
        fields = ['id', 'name', 'slug', 'parent', 'description', 'icon',
                  'order', 'subcategories', 'course_count']

    def get_subcategories(self, obj):
        children = obj.subcategories.filter(is_active=True)
        return CourseCategorySerializer(children, many=True).data

    def get_course_count(self, obj):
        return obj.courses.filter(status='published').count()


class CardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ['id', 'card_id', 'card_type', 'title', 'content',
                  'details', 'points', 'order', 'is_preview']


class CardWithProgressSerializer(serializers.ModelSerializer):
    is_revealed = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    user_answer = serializers.SerializerMethodField()
    is_correct = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = ['id', 'card_id', 'card_type', 'title', 'content',
                  'details', 'points', 'order', 'is_preview',
                  'is_revealed', 'is_completed', 'user_answer', 'is_correct']

    def _get_progress(self, obj):
        enrollment = self.context.get('enrollment')
        if not enrollment:
            return None
        try:
            return obj.progress_records.get(enrollment=enrollment)
        except CardProgress.DoesNotExist:
            return None

    def get_is_revealed(self, obj):
        p = self._get_progress(obj)
        return p.is_revealed if p else False

    def get_is_completed(self, obj):
        p = self._get_progress(obj)
        return p.is_completed if p else False

    def get_user_answer(self, obj):
        p = self._get_progress(obj)
        return p.user_answer if p else None

    def get_is_correct(self, obj):
        p = self._get_progress(obj)
        return p.is_correct if p else None


class CourseListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    instructor_name = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'slug', 'subtitle', 'thumbnail',
                  'category', 'category_name', 'difficulty', 'pricing_type',
                  'price', 'duration_hours', 'total_cards', 'total_points',
                  'enrollment_count', 'average_rating', 'is_featured',
                  'instructor_name', 'is_enrolled', 'user_progress',
                  'learning_outcomes']

    def get_instructor_name(self, obj):
        return f"{obj.instructor.first_name} {obj.instructor.last_name}".strip() or obj.instructor.email

    def get_is_enrolled(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.enrollments.filter(user=request.user).exists()
        return False

    def get_user_progress(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            enrollment = obj.enrollments.filter(user=request.user).first()
            if enrollment:
                return {
                    'progress_percentage': float(enrollment.progress_percentage),
                    'cards_revealed': enrollment.cards_revealed,
                    'points_earned': enrollment.points_earned,
                    'status': enrollment.status,
                }
        return None


class CourseDetailSerializer(CourseListSerializer):
    category = CourseCategorySerializer(read_only=True)
    card_breakdown = serializers.SerializerMethodField()
    reviews_summary = serializers.SerializerMethodField()
    preview_cards = serializers.SerializerMethodField()

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + [
            'description', 'cover_image', 'age_group', 'language',
            'prerequisites', 'instructor_bio', 'published_at',
            'card_breakdown', 'reviews_summary', 'preview_cards',
        ]

    def get_card_breakdown(self, obj):
        cards = obj.cards.filter(is_active=True)
        return {
            'knowledge': cards.filter(card_type='knowledge').count(),
            'quiz': cards.filter(card_type='quiz').count(),
            'action': cards.filter(card_type='action').count(),
            'discussion': cards.filter(card_type='discussion').count(),
            'power': cards.filter(card_type='power').count(),
        }

    def get_reviews_summary(self, obj):
        reviews = obj.reviews.filter(is_approved=True)
        count = reviews.count()
        if count == 0:
            return {'count': 0, 'average': 0, 'distribution': {}}
        from django.db.models import Avg, Count
        avg = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
        dist = {}
        for i in range(1, 6):
            dist[str(i)] = reviews.filter(rating=i).count()
        return {'count': count, 'average': round(float(avg), 2), 'distribution': dist}

    def get_preview_cards(self, obj):
        cards = obj.cards.filter(is_active=True, is_preview=True)
        return CardSerializer(cards, many=True).data


class CourseContentSerializer(serializers.ModelSerializer):
    cards = serializers.SerializerMethodField()
    enrollment = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'slug', 'total_cards', 'total_points', 'cards', 'enrollment']

    def get_cards(self, obj):
        cards = obj.cards.filter(is_active=True).order_by('order')
        enrollment = self.context.get('enrollment')
        return CardWithProgressSerializer(
            cards, many=True, context={'enrollment': enrollment}
        ).data

    def get_enrollment(self, obj):
        enrollment = self.context.get('enrollment')
        if enrollment:
            return EnrollmentSerializer(enrollment).data
        return None


class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    course_slug = serializers.CharField(source='course.slug', read_only=True)
    course_thumbnail = serializers.ImageField(source='course.thumbnail', read_only=True)
    course_category = serializers.CharField(source='course.category.name', read_only=True)
    course_total_cards = serializers.IntegerField(source='course.total_cards', read_only=True)
    course_total_points = serializers.IntegerField(source='course.total_points', read_only=True)

    class Meta:
        model = CourseEnrollment
        fields = ['id', 'course', 'course_title', 'course_slug', 'course_thumbnail',
                  'course_category', 'course_total_cards', 'course_total_points',
                  'status', 'progress_percentage', 'cards_revealed',
                  'points_earned', 'enrolled_at', 'last_accessed_at', 'completed_at']


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = CourseReview
        fields = ['id', 'user', 'course', 'rating', 'review_text',
                  'is_approved', 'created_at', 'user_name']
        read_only_fields = ['user', 'is_approved', 'created_at']

    def get_user_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}".strip() or "Anonymous"

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)
