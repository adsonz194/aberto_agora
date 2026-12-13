"""
Signals para o app subscriptions.
"""
import logging
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils.text import slugify

logger = logging.getLogger(__name__)


@receiver(pre_save, sender="subscriptions.Plan")
def auto_slugify_plan(sender, instance, **kwargs):
    """Gera slug automático para plano."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        counter = 1
        while sender.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(pre_save, sender="subscriptions.Subscription")
def set_subscription_dates(sender, instance, **kwargs):
    """Define datas da assinatura automaticamente."""
    if not instance.starts_at:
        instance.starts_at = timezone.now()
    
    if not instance.ends_at and instance.starts_at:
        instance._calculate_ends_at()
    
    if not instance.billing_period:
        instance.billing_period = instance.plan.billing_period


@receiver(post_save, sender="subscriptions.Payment")
def handle_payment_completion(sender, instance, created, **kwargs):
    """Processa conclusão de pagamento."""
    if instance.status == "completed" and instance.subscription:
        # Atualizar estatísticas do estabelecimento
        from apps.establishments.models import Establishment
        Establishment.objects.filter(pk=instance.establishment_id).update(
            # Incrementar contador de pagamentos bem-sucedidos
        )


@receiver(post_save, sender="subscriptions.Subscription")
def track_subscription_status(sender, instance, created, **kwargs):
    """Track mudanças de status da assinatura."""
    if not created:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            # Note: o status já mudou, então precisaríamos de pre_save para pegar o valor antigo
            # Por simplicidade, logamos o estado atual
            logger.info(
                f"Subscription status: {instance.establishment.name} - {instance.get_status_display()}",
                extra={
                    "subscription_id": str(instance.pk),
                    "establishment_id": str(instance.establishment_id),
                    "status": instance.status,
                }
            )
        except sender.DoesNotExist:
            pass


# Import timezone
from django.utils import timezone