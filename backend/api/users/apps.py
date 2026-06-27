from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "api.users"

    def ready(self):
        """Import signals when app is ready"""
        import api.users.signals
