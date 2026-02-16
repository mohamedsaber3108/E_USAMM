# FILE: backend/api/courses/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from .models import (
    Course, CourseCategory, Card, CourseEnrollment, 
    CardProgress, CourseReview, CourseMedia
)


# ============================================================================
# INLINE ADMIN CLASSES
# ============================================================================

class CardInline(TabularInline):
    """Inline editor for cards within course admin"""
    model = Card
    extra = 0
    fields = ['card_id', 'card_type', 'title', 'points', 'order', 'is_active', 'is_preview']
    ordering = ['order', 'card_type']
    classes = ['collapse']


class CourseMediaInline(TabularInline):
    """Inline editor for media files"""
    model = CourseMedia
    extra = 0
    fields = ['media_type', 'title', 'video_provider', 'video_url', 'file', 'order']
    ordering = ['order']
    classes = ['collapse']


# ============================================================================
# MAIN ADMIN CLASSES
# ============================================================================

@admin.register(CourseCategory)
class CourseCategoryAdmin(ModelAdmin):
    list_display = ['name', 'parent', 'order', 'is_active', 'course_count']
    list_filter = ['is_active', 'parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['order', 'name']
    
    def course_count(self, obj):
        count = obj.courses.filter(status='published').count()
        return format_html('<strong>{}</strong>', count)
    course_count.short_description = _('Published Courses')


@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = [
        'title', 'category', 'difficulty', 'status', 
        'is_featured', 'price_display', 'enrollment_count', 
        'average_rating', 'total_cards'
    ]
    list_filter = ['status', 'difficulty', 'is_featured', 'category', 'pricing_type']
    search_fields = ['title', 'description', 'instructor__email']
    prepopulated_fields = {'slug': ('title',)}
    
    fieldsets = [
        (_('Basic Information'), {
            'fields': ['title', 'slug', 'subtitle', 'description', 'instructor']
        }),
        (_('Categorization'), {
            'fields': ['category', 'subcategory', 'difficulty', 'language']
        }),
        (_('Visual Assets'), {
            'fields': ['thumbnail', 'cover_image']
        }),
        (_('Course Details'), {
            'fields': ['duration_hours', 'age_group', 'learning_outcomes', 'prerequisites']
        }),
        (_('Pricing'), {
            'fields': ['pricing_type', 'price']
        }),
        (_('Publishing'), {
            'fields': ['status', 'is_featured', 'published_at']
        }),
        (_('Statistics (Auto-Calculated)'), {
            'fields': ['total_cards', 'total_points', 'enrollment_count', 'average_rating'],
            'classes': ['collapse']
        }),
    ]
    
    inlines = [CardInline, CourseMediaInline]
    
    readonly_fields = ['total_cards', 'total_points', 'enrollment_count', 'average_rating']
    
    actions = ['publish_courses', 'unpublish_courses', 'feature_courses']
    
    def price_display(self, obj):
        if obj.pricing_type == 'free':
            return format_html('<span style="color: green;">FREE</span>')
        return format_html('<strong>${}</strong>', obj.price)
    price_display.short_description = _('Price')
    
    def publish_courses(self, request, queryset):
        from django.utils import timezone
        count = queryset.update(status='published', published_at=timezone.now())
        self.message_user(request, f'{count} courses published.')
    publish_courses.short_description = _('Publish selected courses')
    
    def unpublish_courses(self, request, queryset):
        count = queryset.update(status='draft')
        self.message_user(request, f'{count} courses unpublished.')
    unpublish_courses.short_description = _('Unpublish selected courses')
    
    def feature_courses(self, request, queryset):
        count = queryset.update(is_featured=True)
        self.message_user(request, f'{count} courses featured.')
    feature_courses.short_description = _('Feature selected courses')


@admin.register(Card)
class CardAdmin(ModelAdmin):
    list_display = [
        'card_id', 'course', 'card_type_badge', 'title', 
        'points', 'order', 'is_active', 'is_preview'
    ]
    list_filter = ['card_type', 'is_active', 'is_preview', 'course']
    search_fields = ['title', 'content', 'course__title']
    ordering = ['course', 'order']
    
    fieldsets = [
        (_('Identification'), {
            'fields': ['course', 'card_id', 'card_type']
        }),
        (_('Content'), {
            'fields': ['title', 'content', 'details']
        }),
        (_('Settings'), {
            'fields': ['points', 'order', 'is_active', 'is_preview']
        }),
    ]
    
    def card_type_badge(self, obj):
        colors = {
            'knowledge': '#EF4444',
            'quiz': '#3B82F6',
            'action': '#10B981',
            'discussion': '#F59E0B',
            'power': '#1F2937',
        }
        color = colors.get(obj.card_type, '#666')
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; '
            'border-radius: 4px; font-weight: bold;">{}</span>',
            color, obj.get_card_type_display().upper()
        )
    card_type_badge.short_description = _('Type')


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(ModelAdmin):
    list_display = [
        'user', 'course', 'status', 'progress_bar', 
        'points_earned', 'enrolled_at', 'last_accessed_at'
    ]
    list_filter = ['status', 'course', 'enrolled_at']
    search_fields = ['user__email', 'course__title']
    readonly_fields = ['progress_percentage', 'cards_revealed', 'points_earned', 
                      'enrolled_at', 'last_accessed_at', 'completed_at']
    
    def progress_bar(self, obj):
        percentage = obj.progress_percentage
        color = '#10B981' if percentage >= 100 else '#3B82F6'
        return format_html(
            '<div style="width: 100px; background: #e5e7eb; border-radius: 4px; overflow: hidden;">'
            '<div style="width: {}%; background: {}; height: 20px; text-align: center; '
            'color: white; font-size: 11px; line-height: 20px;">{:.0f}%</div></div>',
            percentage, color, percentage
        )
    progress_bar.short_description = _('Progress')


@admin.register(CardProgress)
class CardProgressAdmin(ModelAdmin):
    list_display = ['enrollment', 'card', 'is_revealed', 'is_completed', 'revealed_at']
    list_filter = ['is_revealed', 'is_completed', 'card__card_type']
    search_fields = ['enrollment__user__email', 'card__title']
    readonly_fields = ['revealed_at', 'completed_at']


@admin.register(CourseReview)
class CourseReviewAdmin(ModelAdmin):
    list_display = ['user', 'course', 'rating_stars', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'created_at']
    search_fields = ['user__email', 'course__title', 'review_text']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['approve_reviews', 'unapprove_reviews']
    
    def rating_stars(self, obj):
        stars = '⭐' * obj.rating
        return format_html('<span style="font-size: 16px;">{}</span>', stars)
    rating_stars.short_description = _('Rating')
    
    def approve_reviews(self, request, queryset):
        count = queryset.update(is_approved=True)
        self.message_user(request, f'{count} reviews approved.')
    approve_reviews.short_description = _('Approve selected reviews')
    
    def unapprove_reviews(self, request, queryset):
        count = queryset.update(is_approved=False)
        self.message_user(request, f'{count} reviews hidden.')
    unapprove_reviews.short_description = _('Hide selected reviews')


@admin.register(CourseMedia)
class CourseMediaAdmin(ModelAdmin):
    list_display = ['title', 'course', 'media_type', 'video_provider', 'order']
    list_filter = ['media_type', 'video_provider', 'course']
    search_fields = ['title', 'description', 'course__title']