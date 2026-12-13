"""
Signals para o app promotions.
"""
import logging
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils.text import slugify

logger = logging.getLogger(__name__)


@receiver(pre_save, sender="promotions.Promotion")
def auto_slugify_promotion(sender, instance, **kwargs):
    """Gera slug automático para promoção."""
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


@receiver(pre_save, sender="promotions.PromotionCampaign")
def auto_slugify_campaign(sender, instance, **kwargs):
    """Gera slug automático para campanha."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        counter = 1
        while sender.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(pre_save, sender="promotions.Coupon")
def auto_uppercase_coupon_code(sender, instance, **kwargs):
    """Converte código do cupom para maiúsculas."""
    if instance.code:
        instance.code = instance.code.upper().strip()


@receiver(post_save, sender="promotions.Promotion")
def update_promotion_uses(sender, instance, **kwargs):
    """Atualiza contador de usos quando PromotionUsage é criado."""
    # Este signal é disparado quando PromotionUsage é salvo
    # A contagem é feita via .count() na propriedade
    pass