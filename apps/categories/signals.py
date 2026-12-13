"""
Signals para o app categories.
"""
import logging
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils.text import slugify

logger = logging.getLogger(__name__)


@receiver(pre_save, sender="categories.Category")
def auto_slugify_category(sender, instance, **kwargs):
    """Gera slug automático para categoria."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        # Garantir unicidade por estabelecimento
        counter = 1
        while sender.objects.filter(
            establishment=instance.establishment,
            slug=instance.slug
        ).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(pre_save, sender="categories.ProductAttribute")
def auto_slugify_attribute(sender, instance, **kwargs):
    """Gera slug automático para atributo."""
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


@receiver(pre_save, sender="categories.ProductAttributeOption")
def auto_slugify_option(sender, instance, **kwargs):
    """Gera slug automático para opção de atributo."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        counter = 1
        while sender.objects.filter(
            attribute=instance.attribute,
            slug=instance.slug
        ).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(post_save, sender="categories.Category")
def invalidate_category_cache(sender, instance, **kwargs):
    """Invalida cache de categorias."""
    from django.core.cache import cache
    cache.delete(f"establishment:{instance.establishment_id}:categories")
    cache.delete(f"establishment:{instance.establishment_id}:menu_tree")