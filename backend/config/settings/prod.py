from .base import *
import os

DEBUG = False

ALLOWED_HOSTS = [
    "yumi.loaywaleed.tech",
    "api.yumi-toys.com",
    "yumi-toys.com",
    "loaywaleed.tech",
    "127.0.0.1",
    "localhost",
]

# CORS settings for production frontend
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = [
    "https://sojy.vercel.app",
    "https://www.sojy.vercel.app",
    "http://localhost:3000",
    "https://yumi-toys.com",
    "https://www.yumi-toys.com",
]

CSRF_TRUSTED_ORIGINS = [
    "https://sojy.vercel.app",
    "https://www.sojy.vercel.app",
    "https://yumi.loaywaleed.tech",
    "http://localhost:3000",
    "https://yumi-store.com",
    "https://www.yumi-store.com",
]


SESSION_COOKIE_SAMESITE = "None"
CSRF_COOKIE_SAMESITE = "None"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Override JWT cookie settings for production cross-site usage
REST_AUTH["JWT_AUTH_SECURE"] = True
REST_AUTH["JWT_AUTH_SAMESITE"] = "None"
SIMPLE_JWT["AUTH_COOKIE_SECURE"] = True
SIMPLE_JWT["AUTH_COOKIE_SAMESITE"] = "None"
# --- End Production Cookie Settings ---

# DRF Throttling
REST_FRAMEWORK.update(
    {
        "DEFAULT_THROTTLE_CLASSES": [
            "rest_framework.throttling.AnonRateThrottle",
            "rest_framework.throttling.UserRateThrottle",
        ],
        "DEFAULT_THROTTLE_RATES": {
            "anon": "60/minute",
            "user": "120/minute",
            "forget_password": "10/day",
        },
    }
)


# Security Headers
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True


# Email (SMTP) settings for production
# Ensure these environment variables are set in your production environment.
BREVO_API_KEY = os.getenv("BREVO_API_KEY")
EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", f"no-reply@{ALLOWED_HOSTS[0]}")


CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.getenv("REDIS_URL", "redis://127.0.0.1:6379/1"),
    }
}


# Static and media files
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = Path("/var/www/yumi-store-v1/media/media")
STATIC_URL = "/static/"
MEDIA_URL = "/media/"
