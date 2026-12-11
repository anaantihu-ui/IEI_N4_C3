from django.apps import AppConfig


class ComunidadConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "comunidad"
    verbose_name = "Voluntariados y actividades comunitarias"

    def ready(self):
        from . import signals  # noqa: F401
