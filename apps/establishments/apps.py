from django.apps import AppConfig


class EstablishmentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.establishments"
    verbose_name = "Estabelecimentos"
    
    def ready(self):
        import apps.establishments.signals  # noqa