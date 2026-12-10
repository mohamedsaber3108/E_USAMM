from .base import *

import sys

# Silk runs EXPLAIN queries that break query-count tests and aborted
# Postgres transactions, so it stays off under tests (or DISABLE_SILK=1).
_SILK_ON = "test" not in sys.argv and os.getenv("DISABLE_SILK") != "1"

INSTALLED_APPS += ["django_extensions"] + (["silk"] if _SILK_ON else [])

MIDDLEWARE += (["silk.middleware.SilkyMiddleware"] if _SILK_ON else []) + [
    "middleware.request_logging.RequestLoggingMiddleware",
]


INTERNAL_IPS = [
    "127.0.0.1",
]


DEBUG = True
ALLOWED_HOSTS = ["*"]
ACCOUNT_EMAIL_VERIFICATION = "none"

# CORS Configuration for Development
# ===================================
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "http://localhost:8080",
    "https://edu.usamif.com",
]
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True

# CSRF Trusted Origins for Development
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "http://localhost:8080",
    "https://edu.usamif.com",
    "https://edu.usamif.com",
]

# cookie in dev
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
SIMPLE_JWT["AUTH_COOKIE_SECURE"] = False
REST_AUTH["JWT_AUTH_SECURE"] = False

# locmemcache for development
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}

# Silence ratelimit warnings for development (LocMemCache is fine for dev)
SILENCED_SYSTEM_CHECKS = [
    "account.W001",
    "django_ratelimit.E003",
    "django_ratelimit.W001",
]

# DRF Throttling
REST_FRAMEWORK.update(
    {
        "DEFAULT_THROTTLE_CLASSES": [
            "api.core.throttles.ClientIPAnonRateThrottle",
            "api.core.throttles.ClientIPUserRateThrottle",
        ],
        "DEFAULT_THROTTLE_RATES": {
            "anon": "1000000000/day",
            "user": "100000000000/day",
            "forget_password": "1000000000/day",
            "promo_apply": "1000000000/day",
            "ai_credentials_write": "1000000000/day",
            "ai_credentials_test": "1000000000/day",
            "journey_attempt": "30/min",
            "workspace_hint": "20/hour",
            "leaderboard_nearby": "30/min",
            "practice_v2": "60/min",
            "discussion_write": "20/min",
            "admin_pii_export": "1000000000/day",
            "admin_pii_reveal": "1000000000/day",
            "admin_directory_search": "1000000000/day",
        },
    }
)

# Email settings for MailHog
# EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# EMAIL_HOST = "localhost"
# EMAIL_PORT = 1025

BREVO_API_KEY = os.getenv("BREVO_API_KEY")

# In dev, fall back to console backend when no Brevo key is configured so
# password-reset and verification emails are visible in the terminal instead
# of silently failing.
if BREVO_API_KEY:
    EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", f"no-reply@{ALLOWED_HOSTS[0]}")


MEDIA_ROOT = BASE_DIR / "media"
