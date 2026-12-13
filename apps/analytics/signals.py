"""
Signals para o app analytics.
"""
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


@receiver(post_save, sender="analytics.AnalyticsEvent")
def update_daily_metrics(sender, instance, created, **kwargs):
    """Atualiza métricas diárias agregadas (via task assíncrona idealmente)."""
    if not created or not instance.establishment:
        return
    
    # Em produção, isso deveria ser uma task Celery
    # Por agora, logamos para debug
    logger.debug(f"Analytics event for daily metrics: {instance.event_type}")


@receiver(post_save, sender="analytics.AuditLog")
def log_audit_action(sender, instance, created, **kwargs):
    """Log de ações de auditoria."""
    if created:
        logger.info(
            f"Audit: {instance.get_action_display()} - {instance.model_name} #{instance.object_id}",
            extra={
                "user_id": str(instance.user_id) if instance.user_id else None,
                "action": instance.action,
                "model": instance.model_name,
                "object_id": instance.object_id,
                "establishment_id": str(instance.establishment_id) if instance.establishment_id else None,
            }
        )