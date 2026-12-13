"""
Middleware para captura automática de eventos de analytics.
"""
import logging
from django.utils.deprecation import MiddlewareMixin
from django.utils import timezone
from django.urls import resolve, Resolver404

logger = logging.getLogger(__name__)


class AnalyticsMiddleware(MiddlewareMixin):
    """
    Middleware para rastrear eventos automaticamente.
    """
    
    # URLs que não devem ser rastreadas
    EXCLUDED_PATHS = [
        "/admin/",
        "/django-admin/",
        "/api/",
        "/webhooks/",
        "/health/",
        "/static/",
        "/media/",
        "/favicon.ico",
        "/robots.txt",
        "/sitemap.xml",
        "/__debug__/",
    ]
    
    # Mapeamento de padrões de URL para tipos de evento
    URL_EVENT_MAP = {
        # Loja/Estabelecimento
        "store:detail": "store_view",
        "store:menu": "menu_view",
        "store:product_detail": "product_view",
        "store:promotions": "promotion_view",
        
        # Público
        "public:establishment_detail": "store_view",
        "public:establishment_list": "page_view",
        "public:search": "search",
        "public:category_detail": "page_view",
        
        # WhatsApp
        "public:whatsapp_redirect": "whatsapp_click",
        "store:checkout_whatsapp": "whatsapp_order_initiated",
    }
    
    def process_request(self, request):
        # Armazenar tempo de início para calcular duração
        request._analytics_start_time = timezone.now()
        return None
    
    def process_response(self, request, response):
        # Verificar se deve rastrear
        if not self._should_track(request):
            return response
        
        # Determinar tipo de evento
        event_type = self._get_event_type(request)
        if not event_type:
            return response
        
        # Obter estabelecimento se aplicável
        establishment = getattr(request, "establishment", None)
        
        # Preparar metadados
        metadata = self._get_metadata(request, response)
        
        # Registrar evento (assíncrono idealmente)
        self._track_event(
            request=request,
            event_type=event_type,
            establishment=establishment,
            metadata=metadata,
        )
        
        return response
    
    def _should_track(self, request):
        """Verifica se a requisição deve ser rastreada."""
        path = request.path_info
        
        # Excluir paths
        for excluded in self.EXCLUDED_PATHS:
            if path.startswith(excluded):
                return False
        
        # Apenas GET requests para page views
        if request.method not in ["GET", "POST"]:
            return False
        
        # Não rastrear bots conhecidos
        user_agent = request.META.get("HTTP_USER_AGENT", "").lower()
        bot_keywords = ["bot", "crawler", "spider", "scraper", "monitor"]
        if any(keyword in user_agent for keyword in bot_keywords):
            return False
        
        return True
    
    def _get_event_type(self, request):
        """Determina o tipo de evento baseado na URL."""
        try:
            match = resolve(request.path_info)
            url_name = match.url_name
            namespace = match.namespace
            
            # Tentar match exato com namespace
            if namespace and url_name:
                full_name = f"{namespace}:{url_name}"
                if full_name in self.URL_EVENT_MAP:
                    return self.URL_EVENT_MAP[full_name]
            
            # Tentar match apenas com url_name
            if url_name in self.URL_EVENT_MAP:
                return self.URL_EVENT_MAP[url_name]
            
            # Fallback para page_view
            if request.method == "GET":
                return "page_view"
            
        except Resolver404:
            pass
        
        return None
    
    def _get_metadata(self, request, response):
        """Extrai metadados da requisição/resposta."""
        metadata = {
            "method": request.method,
            "status_code": response.status_code,
            "path": request.path_info,
        }
        
        # Query params (exceto sensíveis)
        sensitive_params = ["password", "token", "secret", "key", "csrf"]
        query_params = {}
        for key, value in request.GET.items():
            if not any(sensitive in key.lower() for sensitive in sensitive_params):
                query_params[key] = value
        if query_params:
            metadata["query_params"] = query_params
        
        # Duração da requisição
        if hasattr(request, "_analytics_start_time"):
            duration = (timezone.now() - request._analytics_start_time).total_seconds()
            metadata["duration_seconds"] = round(duration, 3)
        
        return metadata
    
    def _track_event(self, request, event_type, establishment, metadata):
        """Registra evento de analytics."""
        try:
            from apps.analytics.models import AnalyticsEvent
            
            # Obter session key
            session_key = request.session.session_key
            if not session_key:
                request.session.save()
                session_key = request.session.session_key
            
            # Obter usuário
            user = request.user if request.user.is_authenticated else None
            
            # Obter IP
            ip_address = self._get_client_ip(request)
            
            # Obter User Agent
            user_agent = request.META.get("HTTP_USER_AGENT", "")
            
            # Obter Referrer
            referrer = request.META.get("HTTP_REFERER", "")
            
            # Criar evento (em produção, usar Celery task)
            AnalyticsEvent.objects.create(
                event_type=event_type,
                establishment=establishment,
                user=user,
                session_key=session_key or "",
                ip_address=ip_address,
                user_agent=user_agent,
                referrer=referrer,
                url=request.build_absolute_uri(),
                metadata=metadata,
            )
            
        except Exception as e:
            # Não falhar a requisição por erro de analytics
            logger.warning(f"Failed to track analytics event: {e}")
    
    def _get_client_ip(self, request):
        """Obtém IP real do cliente."""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")