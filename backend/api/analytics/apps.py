from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.analytics"
    verbose_name = "Analytics"

    def ready(self):
        # P27-15: the hint endpoint asks services.hint_strategy, which asks the experiments service.
        from services import experiments, hint_strategy

        hint_strategy.register_provider("hint_strategy", lambda user: experiments.variant_for(user, "hint_strategy"))
