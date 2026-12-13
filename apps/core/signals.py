"""
Signals para o Aberto Agora.
"""
import logging
from django.db.models.signals import pre_save, post_save, pre_delete, m2m_changed
from django.dispatch import receiver
from django.utils import timezone
from django.utils.text import slugify

logger = logging.getLogger(__name__)


# ==============================================================================
# SIGNALS DE SLUG AUTOMÁTICO
# ==============================================================================

@receiver(pre_save)
def auto_slugify(sender, instance, **kwargs):
    """
    Gera slug automaticamente para modelos com campo slug.
    """
    # Verificar se o modelo tem campo slug e se está vazio
    if hasattr(instance, "slug") and not instance.slug:
        # Tentar usar name, title ou label como base
        source_field = None
        for field_name in ["name", "title", "label", "username"]:
            if hasattr(instance, field_name) and getattr(instance, field_name):
                source_field = field_name
                break
        
        if source_field:
            base_slug = slugify(getattr(instance, source_field), allow_unicode=True)
            instance.slug = base_slug
            
            # Garantir unicidade se necessário
            if hasattr(instance, "establishment"):
                # Slug único por estabelecimento
                queryset = sender.objects.filter(
                    establishment=instance.establishment,
                    slug=instance.slug,
                )
            else:
                # Slug global único
                queryset = sender.objects.filter(slug=instance.slug)
            
            if instance.pk:
                queryset = queryset.exclude(pk=instance.pk)
            
            counter = 1
            original_slug = instance.slug
            while queryset.exists():
                instance.slug = f"{original_slug}-{counter}"
                counter += 1


# ==============================================================================
# SIGNALS DE TIMESTAMPS E PUBLICAÇÃO
# ==============================================================================

@receiver(pre_save)
def handle_published_at(sender, instance, **kwargs):
    """
    Define published_at automaticamente quando status muda para published.
    """
    if hasattr(instance, "status") and hasattr(instance, "published_at"):
        if instance.pk:
            try:
                old_instance = sender.objects.get(pk=instance.pk)
                if old_instance.status != "published" and instance.status == "published":
                    instance.published_at = timezone.now()
                elif old_instance.status == "published" and instance.status != "published":
                    instance.published_at = None
            except sender.DoesNotExist:
                if instance.status == "published" and not instance.published_at:
                    instance.published_at = timezone.now()
        elif instance.status == "published" and not instance.published_at:
            instance.published_at = timezone.now()


# ==============================================================================
# SIGNALS DE SOFT DELETE
# ==============================================================================

@receiver(pre_delete)
def soft_delete_cascade(sender, instance, **kwargs):
    """
    Cascata de soft delete para modelos relacionados.
    """
    if hasattr(instance, "is_deleted"):
        # Marcar como deletado ao invés de excluir
        if not instance.is_deleted:
            instance.is_deleted = True
            instance.deleted_at = timezone.now()
            instance.save(update_fields=["is_deleted", "deleted_at"])
            # Impedir exclusão real
            raise Exception("Soft delete - use instance.hard_delete() para exclusão permanente")


# ==============================================================================
# SIGNALS DE AUDITORIA
# ==============================================================================

@receiver(post_save)
def log_model_changes(sender, instance, created, **kwargs):
    """
    Log de mudanças em modelos importantes (para auditoria).
    """
    # Lista de modelos que devem ser auditados
    audit_models = [
        "establishments.Establishment",
        "accounts.User",
        "subscriptions.Subscription",
        "subscriptions.Payment",
        "advertising.AdCampaign",
        "products.Product",
    ]
    
    model_label = f"{sender._meta.app_label}.{sender._meta.model_name}"
    
    if model_label in audit_models:
        action = "created" if created else "updated"
        
        # Obter usuário que fez a mudança (se disponível)
        user = getattr(instance, "_changed_by", None)
        
        logger.info(
            f"Model {model_label} {action}",
            extra={
                "model": model_label,
                "instance_id": str(instance.pk),
                "action": action,
                "user_id": str(user.pk) if user else None,
                "timestamp": timezone.now().isoformat(),
            }
        )


# ==============================================================================
# SIGNALS DE CACHE INVALIDATION
# ==============================================================================

@receiver([post_save, post_delete])
def invalidate_establishment_cache(sender, instance, **kwargs):
    """
    Invalida cache relacionado a estabelecimento quando dados mudam.
    """
    from django.core.cache import cache
    
    # Modelos que afetam cache do estabelecimento
    cache_related_models = [
        "establishments.Establishment",
        "products.Product",
        "products.ProductImage",
        "products.ProductAddon",
        "categories.MenuCategory",
        "promotions.Promotion",
        "establishments.BusinessHours",
        "subscriptions.Subscription",
    ]
    
    model_label = f"{sender._meta.app_label}.{sender._meta.model_name}"
    
    if model_label in cache_related_models:
        establishment = None
        
        # Tentar obter estabelecimento do instance
        if hasattr(instance, "establishment"):
            establishment = instance.establishment
        elif hasattr(instance, "establishment_id"):
            from apps.establishments.models import Establishment
            try:
                establishment = Establishment.objects.get(pk=instance.establishment_id)
            except Establishment.DoesNotExist:
                pass
        elif model_label == "establishments.Establishment":
            establishment = instance
        
        if establishment:
            # Invalidar chaves de cache relacionadas
            cache_keys = [
                f"establishment:{establishment.pk}:public",
                f"establishment:{establishment.pk}:menu",
                f"establishment:{establishment.pk}:hours",
                f"establishment:{establishment.pk}:promotions",
                f"establishment:{establishment.slug}:public",
            ]
            cache.delete_many(cache_keys)
            
            # Invalidar cache de listagens
            cache.delete_many([
                "marketplace:homepage",
                "marketplace:categories",
                "marketplace:featured",
                "marketplace:open_now",
            ])


# ==============================================================================
# SIGNALS DE ANALYTICS
# ==============================================================================

@receiver(post_save)
def track_model_creation(sender, instance, created, **kwargs):
    """
    Track creation of important models for analytics.
    """
    if not created:
        return
    
    track_models = [
        "establishments.Establishment",
        "accounts.User",
        "subscriptions.Subscription",
        "advertising.AdCampaign",
    ]
    
    model_label = f"{sender._meta.app_label}.{sender._meta.model_name}"
    
    if model_label in track_models:
        from apps.analytics.models import AnalyticsEvent
        
        try:
            AnalyticsEvent.objects.create(
                event_type=f"model_created_{sender._meta.model_name}",
                establishment=getattr(instance, "establishment", None),
                user=getattr(instance, "user", None) or getattr(instance, "owner", None),
                metadata={
                    "model": model_label,
                    "instance_id": str(instance.pk),
                },
            )
        except Exception as e:
            logger.warning(f"Failed to track model creation: {e}")


# ==============================================================================
# SIGNALS DE M2M
# ==============================================================================

@receiver(m2m_changed)
def track_m2m_changes(sender, instance, action, pk_set, **kwargs):
    """
    Track many-to-many changes for analytics.
    """
    if action not in ["post_add", "post_remove", "post_clear"]:
        return
    
    # Exemplo: track when products are added/removed from categories
    if "product" in sender.__name__.lower() and "category" in sender.__name__.lower():
        from apps.analytics.models import AnalyticsEvent
        
        try:
            AnalyticsEvent.objects.create(
                event_type="m2m_changed",
                establishment=getattr(instance, "establishment", None),
                metadata={
                    "field": sender.__name__,
                    "action": action,
                    "related_ids": list(pk_set) if pk_set else [],
                },
            )
        except Exception as e:
            logger.warning(f"Failed to track M2M change: {e}")