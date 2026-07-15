from django.apps import AppConfig


class CoursesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.courses"

    def ready(self):
        import api.courses.signals  # noqa: F401
