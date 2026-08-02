from django.apps import AppConfig


class GamificationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.gamification"
    verbose_name = "Gamification"

    def ready(self):
        import api.gamification.signals  # noqa: F401
