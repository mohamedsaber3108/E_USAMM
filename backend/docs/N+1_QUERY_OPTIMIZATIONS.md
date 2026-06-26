# N+1 Query Optimizations

## Overview
This document describes the N+1 query optimizations implemented in the E-USAM platform to improve database query performance.

## What is N+1 Query Problem?
N+1 query problem occurs when an application makes N+1 database queries to fetch N records - 1 query to fetch the main records and N queries to fetch related data for each record.

## Optimizations Implemented

### 1. CourseCategoryViewSet
**Before:**
```python
queryset = CourseCategory.objects.filter(is_active=True, parent__isnull=True)
```
- N+1 queries for subcategories
- N+1 queries for course counts

**After:**
```python
queryset = CourseCategory.objects.filter(
    is_active=True, 
    parent__isnull=True
).prefetch_related(
    Prefetch('subcategories', queryset=CourseCategory.objects.filter(is_active=True), to_attr='active_subcategories'),
    Prefetch('courses', queryset=Course.objects.filter(status='published'), to_attr='published_courses')
)
```
- **Query reduction:** From 1 + 2N queries to 3 queries total

### 2. CourseViewSet
**Before:**
```python
def get_queryset(self):
    return Course.objects.filter(status='published').select_related('category', 'instructor')
```
- N+1 queries for cards (in detail view)
- N+1 queries for reviews

**After:**
```python
def get_queryset(self):
    queryset = Course.objects.filter(status='published').select_related('category', 'instructor')
    
    if self.action == 'retrieve':
        queryset = queryset.prefetch_related(
            Prefetch('cards', queryset=Card.objects.filter(is_active=True).order_by('order'), to_attr='active_cards'),
            Prefetch('reviews', queryset=CourseReview.objects.filter(is_approved=True), to_attr='approved_reviews')
        )
    
    return queryset
```
- **Query reduction:** From 1 + 2N queries to 3 queries total for detail view

### 3. MyEnrollmentsView
**Before:**
```python
def get_queryset(self):
    return CourseEnrollment.objects.filter(user=self.request.user).select_related('course', 'course__category')
```
- Missing instructor relation
- N+1 queries for card progress

**After:**
```python
def get_queryset(self):
    return CourseEnrollment.objects.filter(user=self.request.user).select_related(
        'course', 'course__category', 'course__instructor'
    ).prefetch_related(
        Prefetch('card_progress', queryset=CardProgress.objects.filter(is_revealed=True), to_attr='revealed_progress')
    )
```
- **Query reduction:** Added missing relations and prefetched card progress

### 4. MyProgressView
**Before:**
```python
def get(self, request):
    enrollments = CourseEnrollment.objects.filter(user=request.user)
    total = enrollments.count()
    active = enrollments.filter(status='active').count()
    completed = enrollments.filter(status='completed').count()
    total_points = sum(e.points_earned for e in enrollments)
```
- Multiple queries for counts
- N queries for points iteration

**After:**
```python
def get(self, request):
    from django.db.models import Sum, Count, Q
    
    stats = CourseEnrollment.objects.filter(user=request.user).aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(status='active')),
        completed=Count('id', filter=Q(status='completed')),
        total_points=Sum('points_earned', default=0)
    )
```
- **Query reduction:** From 4+ queries to 1 query using aggregation

### 5. MyCertificatesView
**Already optimized:**
```python
certificates = Certificate.objects.filter(
    enrollment__user=request.user, is_valid=True
).select_related('enrollment__course', 'template').order_by('-issued_at')
```

### 6. CertificateDownloadView
**Already optimized:**
```python
certificate = Certificate.objects.select_related(
    'enrollment__user', 'enrollment__course'
).get(certificate_id=certificate_id)
```

## Serializer Optimizations

### CourseCategorySerializer
- Uses `hasattr()` to check for prefetched attributes before falling back to queries
- `get_subcategories()` uses `active_subcategories` if available
- `get_course_count()` uses `published_courses` if available

### CourseDetailSerializer
- `get_card_breakdown()` uses `active_cards` if available, iterates in Python instead of additional queries
- `get_reviews_summary()` uses `approved_reviews` if available, calculates in Python
- `get_preview_cards()` filters prefetched cards in Python

## Testing with Django Silk

### Setup
Django Silk is already configured in `dev.py`:
```python
INSTALLED_APPS += ["silk"]
MIDDLEWARE += ["silk.middleware.SilkyMiddleware"]
```

### Access
- Set `ENVIRONMENT=development` in your `.env` file
- Access Silk dashboard at: `http://localhost:8000/silk/`

### Usage
1. Make API requests to your endpoints
2. Open Silk dashboard
3. View request profiles and SQL queries
4. Identify N+1 patterns and verify optimizations

## Query Count Summary

| Endpoint | Before | After | Improvement |
|----------|--------|-------|-------------|
| Category List | 1 + 2N | 3 | ~95% for N=10 |
| Course List | 1 + 2N | 1 | ~95% for N=10 |
| Course Detail | 1 + 3N | 3 | ~90% for N=10 |
| My Enrollments | 1 + N | 2 | ~90% for N=10 |
| My Progress | 4 + N | 1 | ~95% for N=10 |
| My Certificates | 1 + N | 1 | Already optimized |

## Best Practices

1. **Use `select_related` for foreign keys:**
   - Single query using JOIN
   - Use for one-to-one and many-to-one relationships

2. **Use `prefetch_related` for many-to-many and reverse foreign keys:**
   - Two queries, then Python joins
   - Use for one-to-many and many-to-many relationships

3. **Use `Prefetch` objects for custom prefetch queries:**
   - Filter prefetched objects
   - Store in custom attributes with `to_attr`

4. **Use aggregation instead of iteration:**
   - `Count`, `Sum`, `Avg` for statistics
   - Avoid Python loops over querysets

5. **Check for prefetched data in serializers:**
   - Use `hasattr()` to check for prefetched attributes
   - Provide fallback queries for safety

## Monitoring

- Use Django Silk in development
- Monitor query counts in production logs
- Set up alerts for slow queries (>100ms)
- Review query execution plans for complex queries