"""
Middleware para tratamento de subdomínios e multi-tenancy.
"""
import re
from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.conf import settings


class SubdomainMiddleware(MiddlewareMixin):
    """
    Middleware para extrair subdomínio e configurar request.
    """
    
    def process_request(self, request):
        host = request.get_host().lower()
        
        # Remover porta se presente
        if ":" in host:
            host = host.split(":")[0]
        
        # Extrair subdomínio
        # Ex: gestao.abertoagora.com.br -> gestao
        # Ex: painel.abertoagora.com.br -> painel
        # Ex: www.abertoagora.com.br -> www
        # Ex: abertoagora.com.br -> (nenhum)
        
        domain_parts = host.split(".")
        
        # Configuração do domínio base
        base_domain = getattr(settings, "BASE_DOMAIN", "abertoagora.com.br")
        base_parts = base_domain.split(".")
        
        # Verificar se é subdomínio do domínio base
        if len(domain_parts) > len(base_parts):
            # Verificar se termina com o domínio base
            if domain_parts[-len(base_parts):] == base_parts:
                subdomain = domain_parts[0]
                request.subdomain = subdomain
            else:
                request.subdomain = None
        else:
            request.subdomain = None
        
        # Determinar tipo de área baseado no subdomínio
        if request.subdomain == settings.ADMIN_SUBDOMAIN:
            request.area = "admin"
        elif request.subdomain == settings.MERCHANT_SUBDOMAIN:
            request.area = "merchant"
        else:
            request.area = "public"
        
        # Para desenvolvimento local (localhost:8000)
        if host in ["localhost", "127.0.0.1", "0.0.0.0"] or host.startswith("localhost:") or host.startswith("127.0.0.1:"):
            # Permitir simulação via header ou query param
            request.subdomain = request.headers.get("X-Subdomain") or request.GET.get("subdomain")
            if request.subdomain == settings.ADMIN_SUBDOMAIN:
                request.area = "admin"
            elif request.subdomain == settings.MERCHANT_SUBDOMAIN:
                request.area = "merchant"
            else:
                request.area = "public"
        
        return None


class EstablishmentMiddleware(MiddlewareMixin):
    """
    Middleware para identificar estabelecimento no painel do comerciante.
    """
    
    def process_request(self, request):
        # Só processar se for área do comerciante
        if getattr(request, "area", None) != "merchant":
            return None
        
        if not request.user.is_authenticated:
            return None
        
        # Buscar estabelecimento do usuário
        from apps.establishments.models import EstablishmentUser
        
        # Prioridade: query param > session > primeiro estabelecimento
        establishment_id = request.GET.get("establishment_id")
        
        if establishment_id:
            try:
                eu = EstablishmentUser.objects.select_related("establishment").get(
                    user=request.user,
                    establishment_id=establishment_id,
                    is_active=True,
                )
                request.establishment = eu.establishment
                request.establishment_user = eu
                # Salvar na sessão
                request.session["merchant_establishment_id"] = str(establishment_id)
            except EstablishmentUser.DoesNotExist:
                pass
        elif "merchant_establishment_id" in request.session:
            try:
                eu = EstablishmentUser.objects.select_related("establishment").get(
                    user=request.user,
                    establishment_id=request.session["merchant_establishment_id"],
                    is_active=True,
                )
                request.establishment = eu.establishment
                request.establishment_user = eu
            except EstablishmentUser.DoesNotExist:
                del request.session["merchant_establishment_id"]
        
        # Se ainda não tem, pegar o primeiro
        if not hasattr(request, "establishment"):
            eu = EstablishmentUser.objects.select_related("establishment").filter(
                user=request.user,
                is_active=True,
            ).first()
            
            if eu:
                request.establishment = eu.establishment
                request.establishment_user = eu
                request.session["merchant_establishment_id"] = str(eu.establishment_id)
        
        return None


class TimezoneMiddleware(MiddlewareMixin):
    """
    Middleware para definir fuso horário do usuário.
    """
    
    def process_request(self, request):
        if request.user.is_authenticated and hasattr(request.user, "timezone"):
            import pytz
            try:
                tz = pytz.timezone(request.user.timezone)
                timezone.activate(tz)
            except Exception:
                timezone.deactivate()
        else:
            timezone.deactivate()
        
        return None


# Import timezone
from django.utils import timezone