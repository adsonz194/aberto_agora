"""
Signals para o app administration.
"""
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


@receiver(post_save, sender="administration.PlatformSettings")
def clear_settings_cache(sender, instance, **kwargs):
    """Limpa cache de configurações ao salvar."""
    from django.core.cache import cache
    cache.delete("platform_settings")
    logger.info("Platform settings cache cleared")


@receiver(post_save, sender="administration.MaintenanceWindow")
def handle_maintenance_window(sender, instance, created, **kwargs):
    """Lida com janelas de manutenção."""
    if created and instance.is_active:
        logger.info(f"Maintenance window created: {instance.name} at {instance.starts_at}")
        
        # Se já começou, ativar modo manutenção
        if instance.is_current:
            from apps.administration.models import PlatformSettings
            settings = PlatformSettings.get_settings()
            settings.maintenance_mode = True
            settings.maintenance_message = instance.description or "Manutenção programada em andamento."
            settings.save(update_fields=["maintenance_mode", "maintenance_message"])
            logger.info("Maintenance mode activated due to active maintenance window")