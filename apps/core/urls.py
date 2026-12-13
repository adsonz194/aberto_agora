"""
URLs do app core.
"""
from django.urls import path
from apps.core.views import (
    HealthCheckView,
    RobotsTxtView,
    SitemapIndexView,
    HomePageView,
    MaintenanceView,
    OfflineView,
    SubdomainRedirectView,
)

app_name = "core"

urlpatterns = [
    # Health & Monitoring
    path("health/", HealthCheckView.as_view(), name="health"),
    path("health/<str:check>/", HealthCheckView.as_view(), name="health_detail"),
    
    # SEO
    path("robots.txt", RobotsTxtView.as_view(), name="robots"),
    path("sitemap.xml", SitemapIndexView.as_view(), name="sitemap_index"),
    
    # Homepage
    path("", HomePageView.as_view(), name="home"),
    
    # Errors & Maintenance
    path("maintenance/", MaintenanceView.as_view(), name="maintenance"),
    path("offline/", OfflineView.as_view(), name="offline"),
    
    # Subdomain redirect
    path("redirect/", SubdomainRedirectView.as_view(), name="subdomain_redirect"),
]