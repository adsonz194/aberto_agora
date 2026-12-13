"""
Sitemaps para o Aberto Agora.
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone


class StaticSitemap(Sitemap):
    """
    Sitemap para páginas estáticas.
    """
    changefreq = "weekly"
    priority = 0.8
    
    def items(self):
        return [
            "public:home",
            "public:establishment_list",
            "public:category_list",
            "public:search",
            "account_login",
            "account_signup",
        ]
    
    def location(self, item):
        return reverse(item)
    
    def lastmod(self, item):
        return timezone.now()


class EstablishmentSitemap(Sitemap):
    """
    Sitemap para estabelecimentos (área administrativa).
    """
    changefreq = "daily"
    priority = 0.6
    
    def items(self):
        from apps.establishments.models import Establishment
        return Establishment.objects.filter(
            is_active=True,
            subscription__status="active",
        ).select_related("city").order_by("-updated_at")
    
    def location(self, obj):
        return reverse("public:establishment_detail", kwargs={"slug": obj.slug})
    
    def lastmod(self, obj):
        return obj.updated_at


class EstablishmentPublicSitemap(Sitemap):
    """
    Sitemap para páginas públicas dos estabelecimentos.
    """
    changefreq = "daily"
    priority = 0.9
    
    def items(self):
        from apps.establishments.models import Establishment
        return Establishment.objects.filter(
            is_active=True,
            is_publicly_visible=True,
        ).select_related("city").order_by("-updated_at")
    
    def location(self, obj):
        return reverse("store:detail", kwargs={"slug": obj.slug})
    
    def lastmod(self, obj):
        return obj.updated_at


class CategorySitemap(Sitemap):
    """
    Sitemap para categorias.
    """
    changefreq = "weekly"
    priority = 0.5
    
    def items(self):
        from apps.categories.models import Category
        return Category.objects.filter(
            is_active=True,
        ).order_by("order", "name")
    
    def location(self, obj):
        return reverse("category_public:detail", kwargs={"slug": obj.slug})
    
    def lastmod(self, obj):
        return obj.updated_at