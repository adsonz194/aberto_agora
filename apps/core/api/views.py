"""
Views da API v1 - Core.
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.conf import settings
from django.utils import timezone


class APIRootView(APIView):
    """
    Root endpoint da API v1.
    """
    permission_classes = [AllowAny]
    
    def get(self, request, *args, **kwargs):
        return Response({
            "name": "Aberto Agora API",
            "version": "v1",
            "description": "API para o marketplace regional Aberto Agora",
            "documentation": request.build_absolute_uri("/api/docs/"),
            "endpoints": {
                "establishments": request.build_absolute_uri("/api/v1/estabelecimentos/"),
                "products": request.build_absolute_uri("/api/v1/produtos/"),
                "categories": request.build_absolute_uri("/api/v1/categorias/"),
                "orders": request.build_absolute_uri("/api/v1/pedidos/"),
                "auth": request.build_absolute_uri("/accounts/"),
            },
            "timestamp": timezone.now().isoformat(),
        })


class VersionView(APIView):
    """
    Versão da API.
    """
    permission_classes = [AllowAny]
    
    def get(self, request, *args, **kwargs):
        return Response({
            "version": "1.0.0",
            "build": "development",
            "django_version": "5.0",
            "python_version": "3.12",
            "release_date": "2026-01-01",
        })


class ConfigView(APIView):
    """
    Configurações públicas da plataforma.
    """
    permission_classes = [AllowAny]
    
    def get(self, request, *args, **kwargs):
        return Response({
            "site_name": "Aberto Agora",
            "site_tagline": "Encontre o que está aberto agora na sua região",
            "frontend_url": settings.FRONTEND_URL,
            "privacy_policy_url": settings.PRIVACY_POLICY_URL,
            "terms_of_service_url": settings.TERMS_OF_SERVICE_URL,
            "features": {
                "free_trial": settings.ENABLE_FREE_TRIAL,
                "free_trial_days": settings.FREE_TRIAL_DAYS,
                "payment_integration": settings.ENABLE_PAYMENT_INTEGRATION,
                "whatsapp_api": settings.ENABLE_WHATSAPP_API,
                "analytics": settings.ENABLE_ANALYTICS,
            },
            "subdomains": {
                "admin": settings.ADMIN_SUBDOMAIN,
                "merchant": settings.MERCHANT_SUBDOMAIN,
            },
            "currency": "BRL",
            "timezone": "America/Bahia",
        })


class CitiesAutocompleteView(APIView):
    """
    Autocomplete de cidades/localidades.
    """
    permission_classes = [AllowAny]
    
    def get(self, request, *args, **kwargs):
        from apps.establishments.models import City, Locality
        
        query = request.GET.get("q", "").strip()
        limit = min(int(request.GET.get("limit", 10)), 50)
        
        cities = City.objects.filter(
            name__icontains=query,
            is_active=True,
        ).order_by("name")[:limit]
        
        localities = Locality.objects.filter(
            name__icontains=query,
            is_active=True,
        ).select_related("city").order_by("name")[:limit]
        
        results = []
        
        for city in cities:
            results.append({
                "id": str(city.pk),
                "type": "city",
                "name": city.name,
                "state": city.state,
                "display": f"{city.name} - {city.state}",
            })
        
        for loc in localities:
            results.append({
                "id": str(loc.pk),
                "type": "locality",
                "name": loc.name,
                "city": loc.city.name,
                "state": loc.city.state,
                "display": f"{loc.name}, {loc.city.name} - {loc.city.state}",
            })
        
        return Response({
            "results": results[:limit],
            "total": len(results),
        })


class CategoriesAutocompleteView(APIView):
    """
    Autocomplete de categorias.
    """
    permission_classes = [AllowAny]
    
    def get(self, request, *args, **kwargs):
        from apps.categories.models import Category
        
        query = request.GET.get("q", "").strip()
        limit = min(int(request.GET.get("limit", 10)), 50)
        establishment_id = request.GET.get("establishment_id")
        
        queryset = Category.objects.filter(
            name__icontains=query,
            is_active=True,
        )
        
        if establishment_id:
            # Filtrar categorias que têm estabelecimentos ativos
            queryset = queryset.filter(
                establishments__id=establishment_id,
                establishments__is_active=True,
            ).distinct()
        
        categories = queryset.order_by("order", "name")[:limit]
        
        results = [{
            "id": str(cat.pk),
            "name": cat.name,
            "slug": cat.slug,
            "icon": cat.icon,
            "color": cat.color,
            "display": cat.name,
        } for cat in categories]
        
        return Response({
            "results": results,
            "total": len(results),
        })