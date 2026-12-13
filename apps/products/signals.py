"""
Signals para o app products.
"""
import logging
from django.db.models.signals import pre_save, post_save, m2m_changed
from django.dispatch import receiver
from django.utils.text import slugify
from decimal import Decimal

logger = logging.getLogger(__name__)


@receiver(pre_save, sender="products.Product")
def auto_slugify_product(sender, instance, **kwargs):
    """Gera slug automático para produto."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        counter = 1
        while sender.objects.filter(
            establishment=instance.establishment,
            slug=instance.slug
        ).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(pre_save, sender="products.ProductAddon")
def auto_slugify_addon(sender, instance, **kwargs):
    """Gera slug automático para adicional."""
    # ProductAddon não tem campo slug, usa name
    pass


@receiver(pre_save, sender="products.ProductAddonOption")
def auto_slugify_addon_option(sender, instance, **kwargs):
    """Gera slug automático para opção de adicional."""
    # ProductAddonOption não tem campo slug
    pass


@receiver(post_save, sender="products.Product")
def track_product_status_change(sender, instance, **kwargs):
    """Track mudanças de disponibilidade do produto."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            if old_instance.is_available != instance.is_available:
                logger.info(
                    f"Product availability changed: {instance.name} to {'available' if instance.is_available else 'unavailable'}",
                    extra={
                        "product_id": str(instance.pk),
                        "establishment_id": str(instance.establishment_id),
                        "is_available": instance.is_available,
                    }
                )
        except sender.DoesNotExist:
            pass


@receiver(m2m_changed, sender="products.Product.promotions.through")
def track_product_promotions(sender, instance, action, pk_set, **kwargs):
    """Track associação de promoções a produtos."""
    if action in ["post_add", "post_remove"]:
        logger.info(
            f"Product promotions {action}: {instance.name}",
            extra={
                "product_id": str(instance.pk),
                "promotion_ids": list(pk_set),
            }
        )


@receiver(post_save, sender="products.ProductImage")
def set_first_image_as_main(sender, instance, created, **kwargs):
    """Se for a primeira imagem, definir como principal."""
    if created and instance.order == 0:
        # Verificar se não há outra imagem com order=0
        from apps.products.models import ProductImage
        other_main = ProductImage.objects.filter(
            product=instance.product, order=0
        ).exclude(pk=instance.pk).first()
        
        if other_main:
            other_main.order = 1
            other_main.save(update_fields=["order"])