"""
Signals para o app establishments.
"""
import logging
from django.db.models.signals import post_save, post_delete, m2m_changed, pre_save
from django.dispatch import receiver
from django.utils import timezone

logger = logging.getLogger(__name__)


@receiver(post_save, sender="establishments.Establishment")
def create_establishment_settings(sender, instance, created, **kwargs):
    """Cria configurações padrão ao criar estabelecimento."""
    if created:
        from apps.establishments.models import EstablishmentSettings
        EstablishmentSettings.objects.get_or_create(establishment=instance)


@receiver(post_save, sender="establishments.Establishment")
def create_business_hours(sender, instance, created, **kwargs):
    """Cria horários padrão (fechados) para todos os dias da semana."""
    if created:
        from apps.establishments.models import BusinessHours
        
        for weekday in range(7):
            BusinessHours.objects.get_or_create(
                establishment=instance,
                weekday=weekday,
                defaults={
                    "is_closed": True,
                    "is_active": True,
                    "order": weekday,
                }
            )


@receiver(post_save, sender="establishments.EstablishmentUser")
def log_establishment_user_change(sender, instance, created, **kwargs):
    """Log de mudanças em usuários do estabelecimento."""
    action = "added" if created else "updated"
    logger.info(
        f"EstablishmentUser {action}: {instance.user.email} -> {instance.establishment.name} as {instance.role}",
        extra={
            "user_id": str(instance.user_id),
            "establishment_id": str(instance.establishment_id),
            "role": instance.role,
            "action": action,
        }
    )


@receiver(post_save, sender="establishments.Establishment")
def track_establishment_status_change(sender, instance, **kwargs):
    """Track mudanças de status do estabelecimento."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                logger.info(
                    f"Establishment status changed: {instance.name} from {old_instance.status} to {instance.status}",
                    extra={
                        "establishment_id": str(instance.pk),
                        "old_status": old_instance.status,
                        "new_status": instance.status,
                    }
                )
                
                # Se ativado, verificar assinatura
                if instance.status == "active" and instance.is_publicly_visible:
                    if not instance.has_active_subscription:
                        logger.warning(
                            f"Establishment activated without active subscription: {instance.name}",
                            extra={"establishment_id": str(instance.pk)}
                        )
        except sender.DoesNotExist:
            pass


@receiver(m2m_changed, sender="establishments.Establishment.categories.through")
def track_category_changes(sender, instance, action, pk_set, **kwargs):
    """Track mudanças de categorias do estabelecimento."""
    if action in ["post_add", "post_remove", "post_clear"]:
        logger.info(
            f"Establishment categories {action}: {instance.name}",
            extra={
                "establishment_id": str(instance.pk),
                "action": action,
                "category_ids": list(pk_set) if pk_set else [],
            }
        )


@receiver(pre_save, sender="establishments.Establishment")
def validate_establishment_slug(sender, instance, **kwargs):
    """Valida slug único."""
    if not instance.slug:
        from django.utils.text import slugify
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        counter = 1
        while sender.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(post_delete, sender="establishments.EstablishmentImage")
def delete_image_file(sender, instance, **kwargs):
    """Deleta arquivo do Cloudinary ao remover imagem."""
    if instance.image:
        try:
            instance.image.delete(save=False)
        except Exception as e:
            logger.warning(f"Failed to delete image file: {e}")


@receiver(post_save, sender="establishments.BusinessHoursException")
def invalidate_hours_cache(sender, instance, **kwargs):
    """Invalida cache de horários quando há exceção."""
    from django.core.cache import cache
    cache.delete(f"establishment:{instance.establishment_id}:hours:{instance.date}")


# Signal para atualizar contadores de estatísticas
@receiver(post_save, sender="establishments.Establishment")
def update_establishment_counters(sender, instance, **kwargs):
    """Atualiza contadores denormalizados (views, clicks)."""
    # Estes são atualizados via middleware/analytics, não aqui
    pass