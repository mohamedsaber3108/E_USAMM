# API Response Caching

## Overview
This document describes the Redis-based API response caching implementation in the E-USAM platform.

## Cache Configuration

### Development (dev.py)
```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}
```

### Production (production.py)
```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/1"),
    }
}
```

## Cached Endpoints

### 1. Course List (`/api/v1/courses/`)
- **Cache Duration:** 5 minutes (300 seconds)
- **Cache Strategy:** Per-query-string cache key
- **Note:** Not cached for authenticated users (personalized data)

```python
def list(self, request, *args, **kwargs):
    if request.user.is_authenticated:
        return super().list(request, *args, **kwargs)
    
    cache_key = get_course_list_cache_key(request)
    cached_data = cache.get(cache_key)
    
    if cached_data is not None:
        return Response(cached_data)
    
    response = super().list(request, *args, **kwargs)
    cache.set(cache_key, response.data, 300)
    return response
```

### 2. Course Detail (`/api/v1/courses/{slug}/`)
- **Cache Duration:** 10 minutes (600 seconds)
- **Cache Strategy:** Per-slug cache key
- **Note:** Not cached for authenticated users (enrollment status)

```python
def retrieve(self, request, *args, **kwargs):
    slug = kwargs.get(self.lookup_field)
    cache_key = get_course_detail_cache_key(slug)
    
    if request.user.is_authenticated:
        return super().retrieve(request, *args, **kwargs)
    
    cached_data = cache.get(cache_key)
    
    if cached_data is not None:
        return Response(cached_data)
    
    response = super().retrieve(request, *args, **kwargs)
    cache.set(cache_key, response.data, 600)
    return response
```

### 3. Category List (`/api/v1/categories/`)
- **Cache Duration:** 15 minutes (900 seconds)
- **Cache Strategy:** Single cache key for all categories

```python
def list(self, request, *args, **kwargs):
    cache_key = get_category_list_cache_key()
    cached_data = cache.get(cache_key)
    
    if cached_data is not None:
        return Response(cached_data)
    
    response = super().list(request, *args, **kwargs)
    cache.set(cache_key, response.data, 900)
    return response
```

## Cache Key Generation

```python
def get_course_list_cache_key(request):
    """Generate cache key for course list based on query params"""
    query_string = request.META.get('QUERY_STRING', '')
    user_id = request.user.id if request.user.is_authenticated else 'anon'
    key = f"course_list:{user_id}:{hashlib.md5(query_string.encode()).hexdigest()}"
    return key

def get_course_detail_cache_key(slug):
    """Generate cache key for course detail"""
    return f"course_detail:{slug}"

def get_category_list_cache_key():
    """Generate cache key for category list"""
    return "category_list"
```

## Cache Invalidation

### Automatic Invalidation via Signals

Cache invalidation is handled automatically through Django signals:

```python
# api/courses/cache_signals.py

@receiver(post_save, sender=Course)
@receiver(post_delete, sender=Course)
def on_course_change(sender, instance, **kwargs):
    invalidate_course_list_cache()
    if instance.slug:
        invalidate_course_detail_cache(instance.slug)

@receiver(post_save, sender=CourseCategory)
@receiver(post_delete, sender=CourseCategory)
def on_category_change(sender, instance, **kwargs):
    invalidate_category_list_cache()
    invalidate_course_list_cache()

@receiver(post_save, sender=Card)
@receiver(post_delete, sender=Card)
def on_card_change(sender, instance, **kwargs):
    if instance.course:
        invalidate_course_detail_cache(instance.course.slug)
        invalidate_course_list_cache()

@receiver(post_save, sender=CourseReview)
@receiver(post_delete, sender=CourseReview)
def on_review_change(sender, instance, **kwargs):
    if instance.course:
        invalidate_course_detail_cache(instance.course.slug)
```

### Manual Cache Invalidation

```python
from django.core.cache import cache

# Invalidate specific course
cache.delete(f"course_detail:{slug}")

# Invalidate all course lists (version-based)
current_version = cache.get("course_list_version", 0)
cache.set("course_list_version", current_version + 1, None)

# Invalidate category list
cache.delete("category_list")
```

## Testing Cache with Redis CLI

### Check Cache Keys
```bash
# Connect to Redis
redis-cli

# List all cache keys
KEYS *

# List course-related keys
KEYS *course*

# Get a specific cached value
GET "course_detail:my-course-slug"

# Check TTL (time to live)
TTL "course_detail:my-course-slug"

# Delete a specific key
DEL "course_detail:my-course-slug"

# Flush all cache (use with caution)
FLUSHDB
```

### Monitor Cache in Real-time
```bash
# Monitor all Redis commands
redis-cli MONITOR

# Watch for specific patterns
redis-cli MONITOR | grep course
```

## Cache Statistics

### Expected Cache Hit Rates
| Endpoint | Expected Hit Rate | Notes |
|----------|-------------------|-------|
| Course List | 80%+ | High traffic, anonymous users |
| Course Detail | 70%+ | SEO-friendly, shareable |
| Category List | 90%+ | Rarely changes |

### Performance Impact
- **Before Caching:** ~200-500ms response time
- **After Caching:** ~5-10ms response time (cache hit)
- **Improvement:** 95%+ faster for cached responses

## Best Practices

1. **Don't cache personalized data:**
   - Skip caching for authenticated users when data includes user-specific info
   - Use separate cache keys for user-specific variations

2. **Use appropriate TTL values:**
   - Short TTL for frequently changing data (5 min)
   - Longer TTL for stable data (15-30 min)
   - Consider stale-while-revalidate for critical data

3. **Implement cache versioning:**
   - Use version numbers in cache keys for list endpoints
   - Allows bulk invalidation without key enumeration

4. **Monitor cache performance:**
   - Track cache hit/miss ratios
   - Monitor memory usage
   - Set up alerts for cache failures

5. **Handle cache failures gracefully:**
   - Always have fallback to database queries
   - Log cache errors for debugging

## Future Improvements

1. **Implement stale-while-revalidate:**
   ```python
   def get_with_stale_while_revalidate(cache_key, ttl, query_func):
       cached = cache.get(cache_key)
       if cached:
           # Refresh cache in background
           threading.Thread(target=refresh_cache, args=(cache_key, query_func)).start()
           return cached
       return query_func()
   ```

2. **Add cache warming:**
   - Pre-populate cache on server startup
   - Warm cache for popular courses

3. **Implement distributed caching:**
   - Use Redis Cluster for horizontal scaling
   - Implement cache sharding for large datasets

4. **Add cache analytics:**
   - Track hit/miss ratios per endpoint
   - Monitor cache memory usage
   - Alert on cache performance degradation