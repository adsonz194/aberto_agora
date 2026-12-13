"""
Context processors para o Aberto Agora.
"""
from django.conf import settings
from django.urls import resolve, Resolver404


def site_settings(request):
    """
    Adiciona configurações globais do site ao contexto.
    """
    return {
        "SITE_NAME": "Aberto Agora",
        "SITE_TAGLINE": "Encontre o que está aberto agora na sua região",
        "FRONTEND_URL": settings.FRONTEND_URL,
        "PRIVACY_POLICY_URL": settings.PRIVACY_POLICY_URL,
        "TERMS_OF_SERVICE_URL": settings.TERMS_OF_SERVICE_URL,
        "ENABLE_ANALYTICS": settings.ENABLE_ANALYTICS,
        "ADMIN_SUBDOMAIN": settings.ADMIN_SUBDOMAIN,
        "MERCHANT_SUBDOMAIN": settings.MERCHANT_SUBDOMAIN,
        "CURRENT_YEAR": 2026,
    }


def current_url_name(request):
    """
    Adiciona o nome da URL atual ao contexto.
    Útil para destacar item ativo no menu.
    """
    try:
        match = resolve(request.path_info)
        return {
            "current_url_name": match.url_name,
            "current_namespace": match.namespace,
            "current_app_name": match.app_name,
        }
    except Resolver404:
        return {
            "current_url_name": None,
            "current_namespace": None,
            "current_app_name": None,
        }


def user_establishments(request):
    """
    Adiciona estabelecimentos do usuário ao contexto (se autenticado).
    """
    if request.user.is_authenticated:
        from apps.establishments.models import EstablishmentUser
        
        establishments = EstablishmentUser.objects.filter(
            user=request.user,
            is_active=True,
        ).select_related("establishment").order_by("establishment__name")
        
        return {
            "user_establishments": establishments,
            "user_primary_establishment": establishments.first().establishment if establishments.exists() else None,
        }
    return {
        "user_establishments": [],
        "user_primary_establishment": None,
    }


def subscription_status(request):
    """
    Adiciona status da assinatura do estabelecimento atual (painel do comerciante).
    """
    # Verificar se estamos no painel do comerciante
    subdomain = getattr(request, "subdomain", None)
    if subdomain == settings.MERCHANT_SUBDOMAIN:
        establishment = getattr(request, "establishment", None)
        if establishment:
            from apps.subscriptions.models import Subscription
            
            try:
                subscription = establishment.current_subscription
                return {
                    "current_subscription": subscription,
                    "subscription_is_active": subscription.is_active if subscription else False,
                    "subscription_days_remaining": subscription.days_remaining if subscription else 0,
                    "subscription_plan": subscription.plan if subscription else None,
                }
            except Subscription.DoesNotExist:
                pass
    
    return {
        "current_subscription": None,
        "subscription_is_active": False,
        "subscription_days_remaining": 0,
        "subscription_plan": None,
    }


def feature_flags(request):
    """
    Adiciona feature flags ao contexto.
    """
    return {
        "FEATURE_FREE_TRIAL": settings.ENABLE_FREE_TRIAL,
        "FEATURE_PAYMENT": settings.ENABLE_PAYMENT_INTEGRATION,
        "FEATURE_WHATSAPP_API": settings.ENABLE_WHATSAPP_API,
        "FEATURE_ANALYTICS": settings.ENABLE_ANALYTICS,
    }


def debug_info(request):
    """
    Informações de debug (apenas em desenvolvimento).
    """
    if settings.DEBUG:
        return {
            "DEBUG": True,
            "SQL_QUERIES": getattr(request, "sql_queries", None),
        }
    return {"DEBUG": False}