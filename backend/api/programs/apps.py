from django.apps import AppConfig


class ProgramsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.programs"
    verbose_name = "Programs (diplomas and training)"

    def ready(self):
        from django.db.models.signals import post_save

        from . import admin_cohorts, admin_sessions, signup  # noqa: F401  (register admin pages)
        from .models import ProgramEnrollment

        post_save.connect(
            signup.on_enrollment_saved, sender=ProgramEnrollment, dispatch_uid="programs_waitlist_promote"
        )
