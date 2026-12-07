"""
Production settings for E-USAM platform.
These settings override base.py for secure production deployment.
"""

import os
from django.core.exceptions import ImproperlyConfigured
from .base import *

# SECURITY SETTINGS
# =================


SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY environment variable is required in production")

# DEBUG must be False in production
DEBUG = False

# Allowed hosts - must be explicitly set in production
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "edu.usamif.com,eusam.com,www.eusam.com").split(",")

# HTTPS/SSL Settings
# ==================
if os.environ.get("SECURE_SSL_REDIRECT", "True") == "True":
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# HSTS Settings (HTTP Strict Transport Security)
# ===============================================
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Cookie Security
# ================
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# JWT Cookie Security
# ===================
SIMPLE_JWT.update(
    {
        "AUTH_COOKIE_SECURE": True,
        "AUTH_COOKIE_HTTP_ONLY": True,
        "AUTH_COOKIE_SAMESITE": "Lax",
    }
)

REST_AUTH.update(
    {
        "JWT_AUTH_SECURE": True,
        "JWT_AUTH_HTTPONLY": True,  # dj-rest-auth key name (was JWT_AUTH_HTTP_ONLY, ignored)
        "JWT_AUTH_SAMESITE": "Lax",
    }
)

# CORS Settings - Strict in production
# =====================================
# CORS origins are loaded from environment variable for security
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = os.environ.get(
    "CORS_ALLOWED_ORIGINS", "https://edu.usamif.com,https://eusam.com,https://www.eusam.com"
).split(",")

# CSRF Trusted Origins - Must match CORS origins
# ===============================================
CSRF_TRUSTED_ORIGINS = os.environ.get(
    "CSRF_TRUSTED_ORIGINS", "https://edu.usamif.com,https://eusam.com,https://www.eusam.com"
).split(",")

# Security Headers
# ================
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

# Remove development apps
# =======================
INSTALLED_APPS = [
    app
    for app in INSTALLED_APPS
    if app
    not in [
        "django_extensions",
        "silk",
        "debug_toolbar",
    ]
]

# Remove development middleware
# ==============================
MIDDLEWARE = [
    m
    for m in MIDDLEWARE
    if m
    not in [
        "silk.middleware.SilkyMiddleware",
        "debug_toolbar.middleware.DebugToolbarMiddleware",
    ]
]

# Email settings for production - AWS SES
# =========================================
EMAIL_BACKEND = "services.ses_email_backend.SESEmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "verification@usamif.com")
AWS_SES_REGION = os.environ.get("AWS_SES_REGION", os.environ.get("AWS_REGION", "us-east-2"))

# Throttling for production
# =========================
REST_FRAMEWORK.update(
    {
        "DEFAULT_THROTTLE_CLASSES": [
            "api.core.throttles.ClientIPAnonRateThrottle",
            "api.core.throttles.ClientIPUserRateThrottle",
        ],
        "DEFAULT_THROTTLE_RATES": {
            "anon": "100/day",
            "user": "1000/day",
            "forget_password": "20/hour",
            "promo_apply": "20/hour",
            "contact_form": "5/hour",
            "ai_credentials_write": "20/hour",
            "ai_credentials_test": "30/hour",
            "journey_attempt": "30/min",
            "workspace_hint": "20/hour",
            "leaderboard_nearby": "30/min",
            "practice_v2": "60/min",
            "discussion_write": "20/min",
        },
    }
)

# Logging configuration for production
# ====================================
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} [{request_id}] {message}",
            "style": "{",
        },
    },
    "filters": {
        "scrub": {"()": "services.log_scrub.ScrubFilter"},
        "request_id": {"()": "middleware.request_id.RequestIDFilter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
            "filters": ["scrub", "request_id"],
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            # False: the console handler is set here, so True would print each record twice.
            "propagate": False,
        },
        "django.server": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

# Database - PostgreSQL for production
# =====================================
_POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD")
if not _POSTGRES_PASSWORD:
    raise ImproperlyConfigured("POSTGRES_PASSWORD environment variable is required in production")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "eusam_db"),
        "USER": os.environ.get("POSTGRES_USER", "eusam_user"),
        "PASSWORD": _POSTGRES_PASSWORD,
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}
