from django.apps import AppConfig


class CoursesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.courses"

    def ready(self):
        """Import cache invalidation signals when app is ready."""
        try:
            import api.courses.cache_signals  # noqa: F401
        except ImportError:
            pass
