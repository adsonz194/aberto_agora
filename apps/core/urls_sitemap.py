"""
URLs para sitemaps.
"""
from django.urls import path
from django.contrib.sitemaps.views import sitemap, index
from apps.core.sitemaps import (
    StaticSitemap,
    EstablishmentSitemap,
    CategorySitemap,
    EstablishmentPublicSitemap,
)

# Sitemaps disponíveis
sitemaps = {
    "static": StaticSitemap,
    "establishments": EstablishmentSitemap,
    "categories": CategorySitemap,
    "establishments_public": EstablishmentPublicSitemap,
}

app_name = "sitemap"

urlpatterns = [
    path("sitemap.xml", index, {"sitemaps": sitemaps}, name="sitemap_index"),
    path("sitemap-<section>.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap_section"),
]