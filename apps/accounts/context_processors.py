"""
Context processors para o app accounts.
"""
from django.conf import settings


def subdomain_processor(request):
    """
    Adiciona informações de subdomínio ao contexto.
    """
    subdomain = getattr(request, "subdomain", None)
    area = getattr(request, "area", "public")
    
    return {
        "current_subdomain": subdomain,
        "current_area": area,
        "is_admin_area": area == "admin",
        "is_merchant_area": area == "merchant",
        "is_public_area": area == "public",
        "ADMIN_SUBDOMAIN": settings.ADMIN_SUBDOMAIN,
        "MERCHANT_SUBDOMAIN": settings.MERCHANT_SUBDOMAIN,
    }


def user_permissions_processor(request):
    """
    Adiciona permissões do usuário ao contexto.
    """
    if request.user.is_authenticated:
        return {
            "user_is_admin": request.user.is_admin,
            "user_is_merchant": request.user.is_merchant,
            "user_can_access_admin": request.user.can_access_admin,
            "user_can_access_merchant": request.user.can_access_merchant_panel,
        }
    return {
        "user_is_admin": False,
        "user_is_merchant": False,
        "user_can_access_admin": False,
        "user_can_access_merchant": False,
    }