from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.core"

    def ready(self):
        import api.core.signals  # noqa
        from api.core.engines.setup import initialize_engines
        initialize_engines()
