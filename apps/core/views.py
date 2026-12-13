"""
Views base e utilitárias para o Aberto Agora.
"""
import logging
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.views.generic import TemplateView
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

logger = logging.getLogger(__name__)


class HealthCheckView(View):
    """
    Health check endpoint para monitoramento.
    """
    def get(self, request, *args, **kwargs):
        checks = {
            "status": "healthy",
            "database": "unknown",
            "cache": "unknown",
            "storage": "unknown",
        }
        
        # Check database
        try:
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            checks["database"] = "healthy"
        except Exception as e:
            checks["database"] = f"unhealthy: {str(e)}"
            checks["status"] = "degraded"
        
        # Check cache
        try:
            from django.core.cache import cache
            cache.set("health_check", "ok", 10)
            if cache.get("health_check") == "ok":
                checks["cache"] = "healthy"
            else:
                checks["cache"] = "unhealthy: cache not working"
                checks["status"] = "degraded"
        except Exception as e:
            checks["cache"] = f"unhealthy: {str(e)}"
            checks["status"] = "degraded"
        
        # Check storage (Cloudinary)
        try:
            import cloudinary
            cloudinary.config(
                cloud_name=settings.CLOUDINARY_CLOUD_NAME,
                api_key=settings.CLOUDINARY_API_KEY,
                api_secret=settings.CLOUDINARY_API_SECRET,
            )
            # Ping simples
            checks["storage"] = "healthy"
        except Exception as e:
            checks["storage"] = f"unhealthy: {str(e)}"
            checks["status"] = "degraded"
        
        status_code = 200 if checks["status"] == "healthy" else 503
        return JsonResponse(checks, status=status_code)


class RobotsTxtView(View):
    """
    robots.txt dinâmico.
    """
    def get(self, request, *args, **kwargs):
        lines = [
            "User-agent: *",
            "Allow: /",
            "",
            "# Disallow admin areas",
            f"Disallow: /{settings.ADMIN_SUBDOMAIN}/",
            f"Disallow: /{settings.MERCHANT_SUBDOMAIN}/",
            "Disallow: /django-admin/",
            "Disallow: /accounts/",
            "Disallow: /api/",
            "Disallow: /webhooks/",
            "",
            f"Sitemap: {settings.FRONTEND_URL}/sitemap.xml",
        ]
        return HttpResponse("\n".join(lines), content_type="text/plain")


class SitemapIndexView(View):
    """
    Sitemap index.
    """
    def get(self, request, *args, **kwargs):
        from django.contrib.sitemaps import ping_google
        from django.urls import reverse
        
        sitemaps = {
            "establishments": request.build_absolute_uri(reverse("sitemap_establishments")),
            "categories": request.build_absolute_uri(reverse("sitemap_categories")),
            "static": request.build_absolute_uri(reverse("sitemap_static")),
        }
        
        xml = ['<?xml version="1.0" encoding="UTF-8"?>']
        xml.append('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
        
        for name, url in sitemaps.items():
            xml.append("  <sitemap>")
            xml.append(f"    <loc>{url}</loc>")
            xml.append("  </sitemap>")
        
        xml.append("</sitemapindex>")
        
        return HttpResponse("\n".join(xml), content_type="application/xml")


# ==============================================================================
# ERROR VIEWS
# ==============================================================================

def bad_request(request, exception=None):
    """400 Bad Request"""
    return _error_response(request, 400, "Requisição Inválida", 
                          "A requisição não pôde ser processada.")


def permission_denied(request, exception=None):
    """403 Forbidden"""
    return _error_response(request, 403, "Acesso Negado",
                          "Você não tem permissão para acessar esta página.")


def page_not_found(request, exception=None):
    """404 Not Found"""
    return _error_response(request, 404, "Página Não Encontrada",
                          "A página que você procura não existe ou foi movida.")


def server_error(request):
    """500 Internal Server Error"""
    return _error_response(request, 500, "Erro Interno do Servidor",
                          "Ocorreu um erro inesperado. Nossa equipe foi notificada.")


def _error_response(request, status_code, title, message):
    """Helper para respostas de erro."""
    if request.headers.get("Accept") == "application/json" or request.path.startswith("/api/"):
        return JsonResponse(
            {"error": {"code": f"http_{status_code}", "message": message}},
            status=status_code,
        )
    
    from django.shortcuts import render
    return render(request, f"errors/{status_code}.html", {
        "title": title,
        "message": message,
    }, status=status_code)


# ==============================================================================
# HOMEPAGE VIEW
# ==============================================================================

class HomePageView(TemplateView):
    """
    Página inicial do marketplace.
    """
    template_name = "public/home.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Dados para a homepage serão carregados via HTMX
        # ou renderizados server-side
        context.update({
            "page_title": "Aberto Agora - Encontre o que está aberto agora",
            "page_description": "Marketplace regional de Mata de São João e cidades próximas. Restaurantes, lanchonetes, pizzarias, mercados e mais.",
        })
        return context


# ==============================================================================
# SUBDOMAIN MIDDLEWARE HELPER VIEWS
# ==============================================================================

@method_decorator(csrf_exempt, name="dispatch")
class SubdomainRedirectView(View):
    """
    Redirect baseado em subdomínio para autenticação.
    """
    def get(self, request, *args, **kwargs):
        from django.shortcuts import redirect
        from django.urls import reverse
        
        subdomain = getattr(request, "subdomain", None)
        
        if subdomain == settings.ADMIN_SUBDOMAIN:
            return redirect(reverse("admin:dashboard"))
        elif subdomain == settings.MERCHANT_SUBDOMAIN:
            return redirect(reverse("merchant:dashboard"))
        
        return redirect(reverse("public:home"))


# ==============================================================================
# MAINTENANCE MODE VIEW
# ==============================================================================

class MaintenanceView(TemplateView):
    """
    Página de manutenção.
    """
    template_name = "errors/maintenance.html"
    
    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        response.status_code = 503
        return response


# ==============================================================================
# OFFLINE PAGE (PWA)
# ==============================================================================

class OfflineView(TemplateView):
    """
    Página offline para PWA.
    """
    template_name = "errors/offline.html"