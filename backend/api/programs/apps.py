from django.apps import AppConfig


class ProgramsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.programs"
    verbose_name = "Programs (diplomas and training)"

    def ready(self):
        from django.db.models.signals import post_save, pre_save

        from . import admin_cohorts, admin_sessions, signup  # noqa: F401  (register admin pages)
        from . import cohort_automations  # noqa: F401  (registers the P20 release guard)
        from .models import ProgramEnrollment
        from .roster import register_adapter

        pre_save.connect(
            signup.lock_cohort_before_enrollment_save, sender=ProgramEnrollment, dispatch_uid="programs_cohort_lock_first"
        )
        post_save.connect(
            signup.on_enrollment_saved, sender=ProgramEnrollment, dispatch_uid="programs_waitlist_promote"
        )

        register_adapter()  # the cohort roster kind of the P24 import registry

        from . import assessment, rules

        # P19-A7-T5: the final exam gates completion (and so the certificate). False while its flag is off.
        rules.EXTERNAL_CHECKS.setdefault("require_final_assessment", assessment.final_assessment_check)
