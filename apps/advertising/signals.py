"""
Signals para o app advertising.
"""
import logging
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.utils.text import slugify

logger = logging.getLogger(__name__)


@receiver(pre_save, sender="advertising.AdBanner")
def auto_slugify_banner(sender, instance, **kwargs):
    """Gera slug automático para banner."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        counter = 1
        while sender.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(pre_save, sender="advertising.AdCampaign")
def auto_slugify_campaign(sender, instance, **kwargs):
    """Gera slug automático para campanha."""
    if not instance.slug and instance.name:
        base_slug = slugify(instance.name, allow_unicode=True)
        instance.slug = base_slug
        
        counter = 1
        while sender.objects.filter(slug=instance.slug).exclude(pk=instance.pk).exists():
            instance.slug = f"{base_slug}-{counter}"
            counter += 1


@receiver(post_save, sender="advertising.AdBanner")
def update_banner_stats(sender, instance, **kwargs):
    """Atualiza estatísticas do banner."""
    # As estatísticas são atualizadas via tasks/analytics
    pass


@receiver(post_save, sender="advertising.AdCampaign")
def update_campaign_stats(sender, instance, **kwargs):
    """Atualiza estatísticas agregadas da campanha."""
    if instance.status == "active":
        from django.db.models import Sum
        from apps.advertising.models import AdBanner
        
        banners = instance.banners.filter(is_active=True, is_deleted=False)
        instance.total_impressions = banners.aggregate(Sum("impressions_count"))["impressions_count__sum"] or 0
        instance.total_clicks = banners.aggregate(Sum("clicks_count"))["clicks_count__sum"] or 0
        instance.save(update_fields=["total_impressions", "total_clicks"])