"""
Configuração de URLs principal do Aberto Agora.

Roteamento baseado em subdomínios:
- gestao.abertoagora.com.br -> Painel Administrativo
- painel.abertoagora.com.br -> Painel do Comerciante
- www.abertoagora.com.br / abertoagora.com.br -> Área Pública (Marketplace)
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from django.views.i18n import set_language

from apps.accounts.views import SubdomainRedirectView

urlpatterns = [
    # ==========================================================================
    # INTERNACIONALIZAÇÃO
    # ==========================================================================
    path("i18n/", include("django.conf.urls.i18n")),
    path("set-language/", set_language, name="set_language"),
    
    # ==========================================================================
    # ADMIN DJANGO (apenas para superusers via subdomínio admin)
    # ==========================================================================
    path("django-admin/", admin.site.urls),
    
    # ==========================================================================
    # AUTENTICAÇÃO (ALL AUTH)
    # ==========================================================================
    path("accounts/", include("allauth.urls")),
    path("accounts/2fa/", include("two_factor.urls", namespace="two_factor")),
    
    # ==========================================================================
    # APPS - Área Pública (Marketplace)
    # ==========================================================================
    path("", include("apps.establishments.urls_public", namespace="public")),
    path("loja/", include("apps.establishments.urls_store", namespace="store")),
    path("categoria/", include("apps.categories.urls_public", namespace="category_public")),
    path("busca/", include("apps.establishments.urls_search", namespace="search")),
    path("promocoes/", include("apps.promotions.urls_public", namespace="promotions_public")),
    
    # ==========================================================================
    # APPS - Painel do Comerciante
    # ==========================================================================
    path("painel/", include("apps.establishments.urls_merchant", namespace="merchant")),
    path("painel/cardapio/", include("apps.products.urls_merchant", namespace="merchant_products")),
    path("painel/promocoes/", include("apps.promotions.urls_merchant", namespace="merchant_promotions")),
    path("painel/horarios/", include("apps.establishments.urls_hours", namespace="merchant_hours")),
    path("painel/assinatura/", include("apps.subscriptions.urls_merchant", namespace="merchant_subscriptions")),
    path("painel/estatisticas/", include("apps.analytics.urls_merchant", namespace="merchant_analytics")),
    path("painel/configuracoes/", include("apps.accounts.urls_merchant", namespace="merchant_account")),
    
    # ==========================================================================
    # APPS - Painel Administrativo
    # ==========================================================================
    path("admin/", include("apps.administration.urls", namespace="admin")),
    path("admin/estabelecimentos/", include("apps.establishments.urls_admin", namespace="admin_establishments")),
    path("admin/usuarios/", include("apps.accounts.urls_admin", namespace="admin_users")),
    path("admin/categorias/", include("apps.categories.urls_admin", namespace="admin_categories")),
    path("admin/planos/", include("apps.subscriptions.urls_admin", namespace="admin_plans")),
    path("admin/assinaturas/", include("apps.subscriptions.urls_admin_subscriptions", namespace="admin_subscriptions")),
    path("admin/publicidade/", include("apps.advertising.urls_admin", namespace="admin_advertising")),
    path("admin/relatorios/", include("apps.analytics.urls_admin", namespace="admin_analytics")),
    path("admin/configuracoes/", include("apps.administration.urls_settings", namespace="admin_settings")),
    
    # ==========================================================================
    # API (para HTMX, AJAX, futuras integrações)
    # ==========================================================================
    path("api/v1/", include("apps.core.urls_api", namespace="api_v1")),
    path("api/v1/estabelecimentos/", include("apps.establishments.urls_api", namespace="api_establishments")),
    path("api/v1/produtos/", include("apps.products.urls_api", namespace="api_products")),
    path("api/v1/categorias/", include("apps.categories.urls_api", namespace="api_categories")),
    path("api/v1/pedidos/", include("apps.products.urls_orders_api", namespace="api_orders")),
    
    # ==========================================================================
    # WEBHOOKS (Pagamentos, WhatsApp, etc.)
    # ==========================================================================
    path("webhooks/", include("apps.core.urls_webhooks", namespace="webhooks")),
    
    # ==========================================================================
    # SAÚDE E MONITORAMENTO
    # ==========================================================================
    path("health/", include("apps.core.urls_health", namespace="health")),
    
    # ==========================================================================
    # REDIRECTS E PÁGINAS ESTÁTICAS
    # ==========================================================================
    path("favicon.ico", RedirectView.as_view(url="/static/favicon.ico", permanent=True)),
    path("robots.txt", include("apps.core.urls_robots")),
    path("sitemap.xml", include("apps.core.urls_sitemap")),
]

# ==============================================================================
# DEBUG TOOLBAR E MEDIA FILES (apenas desenvolvimento)
# ==============================================================================
if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path("__debug__/", include(debug_toolbar.urls)),
    ] + urlpatterns
    
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# ==============================================================================
# HANDLERS DE ERRO PERSONALIZADOS
# ==============================================================================
handler400 = "apps.core.views.bad_request"
handler403 = "apps.core.views.permission_denied"
handler404 = "apps.core.views.page_not_found"
handler500 = "apps.core.views.server_error"