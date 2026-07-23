# Generated performance optimization migration

from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Add indexes for frequently queried fields to improve performance.
    
    Indexes added:
    - Course: slug (unique lookup), status+is_featured (catalog filtering)
    - CourseCategory: slug+is_active (category lookup)
    - Card: course+is_active+order (card listing)
    - CourseEnrollment: user+status (user dashboard)
    """

    dependencies = [
        ('courses', '0005_courserequest_quality_fields'),
    ]

    operations = [
        # Course indexes - most frequently queried
        migrations.AddIndex(
            model_name='course',
            index=models.Index(fields=['slug'], name='course_slug_idx'),
        ),
        migrations.AddIndex(
            model_name='course',
            index=models.Index(fields=['status', 'is_featured', '-published_at'], name='course_status_featured_idx'),
        ),
        migrations.AddIndex(
            model_name='course',
            index=models.Index(fields=['category', 'status'], name='course_category_status_idx'),
        ),
        migrations.AddIndex(
            model_name='course',
            index=models.Index(fields=['instructor', 'status'], name='course_instructor_status_idx'),
        ),
        
        # CourseCategory indexes
        migrations.AddIndex(
            model_name='coursecategory',
            index=models.Index(fields=['slug', 'is_active'], name='category_slug_active_idx'),
        ),
        migrations.AddIndex(
            model_name='coursecategory',
            index=models.Index(fields=['parent', 'is_active'], name='category_parent_active_idx'),
        ),
        
        # Card indexes - for course content loading
        migrations.AddIndex(
            model_name='card',
            index=models.Index(fields=['course', 'is_active', 'order'], name='card_course_active_order_idx'),
        ),
        
        # CourseEnrollment indexes - for user dashboard
        migrations.AddIndex(
            model_name='courseenrollment',
            index=models.Index(fields=['user', 'status'], name='enrollment_user_status_idx'),
        ),
        migrations.AddIndex(
            model_name='courseenrollment',
            index=models.Index(fields=['user', '-last_accessed_at'], name='enrollment_user_recent_idx'),
        ),
        
        # CourseReview indexes
        migrations.AddIndex(
            model_name='coursereview',
            index=models.Index(fields=['course', 'is_approved', '-created_at'], name='review_course_approved_idx'),
        ),
        
        # Domain indexes
        migrations.AddIndex(
            model_name='domain',
            index=models.Index(fields=['slug', 'active'], name='domain_slug_active_idx'),
        ),
    ]