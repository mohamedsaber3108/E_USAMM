from django.apps import AppConfig


class ProgramsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.programs"
    verbose_name = "Programs (diplomas and training)"

    def ready(self):
        from . import admin_sessions  # noqa: F401  (registers ProgramSession in admin)
        from .roster import register_adapter

        register_adapter()  # the cohort roster kind of the P24 import registry
