"""
Modelos de analytics, eventos e métricas.
"""
import uuid
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import TimeStampedUUIDModel, EstablishmentOwnedModel
from apps.core.managers import AnalyticsManager, EstablishmentManager


class AnalyticsEvent(TimeStampedUUIDModel, EstablishmentOwnedModel):
    """
    Eventos de analytics (visualizações, cliques, buscas, etc.).
    """
    class EventType(models.TextChoices):
        # Página
        PAGE_VIEW = "page_view", _("Visualização de página")
        STORE_VIEW = "store_view", _("Visualização de loja")
        MENU_VIEW = "menu_view", _("Visualização de cardápio")
        PRODUCT_VIEW = "product_view", _("Visualização de produto")
        PROMOTION_VIEW = "promotion_view", _("Visualização de promoção")
        
        # Busca
        SEARCH = "search", _("Busca")
        SEARCH_RESULT_CLICK = "search_result_click", _("Clique em resultado de busca")
        CATEGORY_FILTER = "category_filter", _("Filtro por categoria")
        CITY_FILTER = "city_filter", _("Filtro por cidade")
        
        # WhatsApp
        WHATSAPP_CLICK = "whatsapp_click", _("Clique no WhatsApp")
        WHATSAPP_ORDER_INITIATED = "whatsapp_order_initiated", _("Pedido iniciado via WhatsApp")
        
        # Promoções
        PROMOTION_CLICK = "promotion_click", _("Clique em promoção")
        PROMOTION_USED = "promotion_used", _("Promoção utilizada")
        
        # Anúncios
        AD_IMPRESSION = "ad_impression", _("Impressão de anúncio")
        AD_CLICK = "ad_click", _("Clique em anúncio")
        
        # Usuário
        USER_SIGNUP = "user_signup", _("Cadastro de usuário")
        USER_LOGIN = "user_login", _("Login de usuário")
        ESTABLISHMENT_FAVORITE = "establishment_favorite", _("Estabelecimento favoritado")
        
        # Comerciante
        MERCHANT_LOGIN = "merchant_login", _("Login do comerciante")
        MENU_UPDATED = "menu_updated", _("Cardápio atualizado")
        PRODUCT_CREATED = "product_created", _("Produto criado")
        HOURS_UPDATED = "hours_updated", _("Horários atualizados")
    
    event_type = models.CharField(
        _("tipo de evento"), max_length=50,
        choices=EventType.choices,
        db_index=True,
    )
    
    # Usuário/Sessão
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analytics_events",
        verbose_name=_("usuário"),
    )
    session_key = models.CharField(_("chave da sessão"), max_length=40, db_index=True)
    
    # Contexto da requisição
    ip_address = models.GenericIPAddressField(_("IP"), blank=True, null=True)
    user_agent = models.TextField(_("user agent"), blank=True)
    referrer = models.URLField(_("referrer"), blank=True)
    url = models.CharField(_("URL"), max_length=500, blank=True)
    
    # Geolocalização
    country = models.CharField(_("país"), max_length=2, default="BR")
    state = models.CharField(_("estado"), max_length=2, blank=True)
    city = models.CharField(_("cidade"), max_length=100, blank=True)
    
    # Dispositivo
    device_type = models.CharField(_("tipo de dispositivo"), max_length=20, blank=True)
    browser = models.CharField(_("navegador"), max_length=50, blank=True)
    os = models.CharField(_("sistema operacional"), max_length=50, blank=True)
    
    # Dados do evento
    metadata = models.JSONField(_("metadados"), default=dict, blank=True)
    
    objects = AnalyticsManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("evento de analytics")
        verbose_name_plural = _("eventos de analytics")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["establishment", "event_type", "created_at"]),
            models.Index(fields=["event_type", "created_at"]),
            models.Index(fields=["session_key", "created_at"]),
            models.Index(fields=["user", "created_at"]),
        ]
    
    def __str__(self):
        return f"{self.get_event_type_display()} - {self.establishment or 'Plataforma'} - {self.created_at}"


class DailyMetrics(TimeStampedUUIDModel, EstablishmentOwnedModel):
    """
    Métricas diárias agregadas por estabelecimento.
    """
    date = models.DateField(_("data"), db_index=True)
    
    # Visualizações
    page_views = models.PositiveIntegerField(_("visualizações de página"), default=0)
    store_views = models.PositiveIntegerField(_("visualizações da loja"), default=0)
    menu_views = models.PositiveIntegerField(_("visualizações do cardápio"), default=0)
    product_views = models.PositiveIntegerField(_("visualizações de produtos"), default=0)
    promotion_views = models.PositiveIntegerField(_("visualizações de promoções"), default=0)
    
    # WhatsApp
    whatsapp_clicks = models.PositiveIntegerField(_("cliques no WhatsApp"), default=0)
    whatsapp_orders = models.PositiveIntegerField(_("pedidos via WhatsApp"), default=0)
    
    # Busca
    search_appearances = models.PositiveIntegerField(_("aparições em buscas"), default=0)
    search_clicks = models.PositiveIntegerField(_("cliques em buscas"), default=0)
    
    # Anúncios
    ad_impressions = models.PositiveIntegerField(_("impressões de anúncios"), default=0)
    ad_clicks = models.PositiveIntegerField(_("cliques em anúncios"), default=0)
    
    # Usuários únicos
    unique_visitors = models.PositiveIntegerField(_("visitantes únicos"), default=0)
    unique_sessions = models.PositiveIntegerField(_("sessões únicas"), default=0)
    
    # Produtos mais vistos (JSON)
    top_products = models.JSONField(_("produtos mais vistos"), default=list, blank=True)
    top_categories = models.JSONField(_("categorias mais vistas"), default=list, blank=True)
    
    objects = EstablishmentManager()
    
    class Meta:
        verbose_name = _("métrica diária")
        verbose_name_plural = _("métricas diárias")
        ordering = ["-date"]
        unique_together = [["establishment", "date"]]
        indexes = [
            models.Index(fields=["establishment", "date"]),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.date}"


class PlatformMetrics(TimeStampedUUIDModel):
    """
    Métricas diárias da plataforma (agregadas).
    """
    date = models.DateField(_("data"), unique=True, db_index=True)
    
    # Estabelecimentos
    total_establishments = models.PositiveIntegerField(_("total estabelecimentos"), default=0)
    active_establishments = models.PositiveIntegerField(_("estabelecimentos ativos"), default=0)
    new_establishments = models.PositiveIntegerField(_("novos estabelecimentos"), default=0)
    
    # Assinaturas
    active_subscriptions = models.PositiveIntegerField(_("assinaturas ativas"), default=0)
    new_subscriptions = models.PositiveIntegerField(_("novas assinaturas"), default=0)
    cancelled_subscriptions = models.PositiveIntegerField(_("assinaturas canceladas"), default=0)
    expired_subscriptions = models.PositiveIntegerField(_("assinaturas expiradas"), default=0)
    mrr = models.DecimalField(_("MRR (Receita Recorrente Mensal)"), max_digits=12, decimal_places=2, default=0)
    
    # Pagamentos
    successful_payments = models.PositiveIntegerField(_("pagamentos bem-sucedidos"), default=0)
    failed_payments = models.PositiveIntegerField(_("pagamentos falhados"), default=0)
    revenue = models.DecimalField(_("receita"), max_digits=12, decimal_places=2, default=0)
    
    # Tráfego
    total_visits = models.PositiveIntegerField(_("total de visitas"), default=0)
    unique_visitors = models.PositiveIntegerField(_("visitantes únicos"), default=0)
    whatsapp_clicks = models.PositiveIntegerField(_("cliques no WhatsApp"), default=0)
    
    # Publicidade
    active_campaigns = models.PositiveIntegerField(_("campanhas ativas"), default=0)
    ad_revenue = models.DecimalField(_("receita de anúncios"), max_digits=12, decimal_places=2, default=0)
    
    class Meta:
        verbose_name = _("métrica da plataforma")
        verbose_name_plural = _("métricas da plataforma")
        ordering = ["-date"]
    
    def __str__(self):
        return f"Plataforma - {self.date}"


class Report(TimeStampedUUIDModel):
    """
    Relatórios gerados (PDF, Excel, etc.).
    """
    class Type(models.TextChoices):
        ESTABLISHMENT_MONTHLY = "establishment_monthly", _("Mensal do Estabelecimento")
        ESTABLISHMENT_WEEKLY = "establishment_weekly", _("Semanal do Estabelecimento")
        PLATFORM_MONTHLY = "platform_monthly", _("Mensal da Plataforma")
        PLATFORM_WEEKLY = "platform_weekly", _("Semanal da Plataforma")
        AD_CAMPAIGN = "ad_campaign", _("Campanha Publicitária")
        SUBSCRIPTION = "subscription", _("Assinaturas")
        CUSTOM = "custom", _("Personalizado")
    
    class Status(models.TextChoices):
        PENDING = "pending", _("Pendente")
        GENERATING = "generating", _("Gerando")
        COMPLETED = "completed", _("Concluído")
        FAILED = "failed", _("Falhou")
    
    report_type = models.CharField(
        _("tipo"), max_length=30,
        choices=Type.choices,
    )
    
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
        verbose_name=_("estabelecimento"),
    )
    
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_reports",
        verbose_name=_("gerado por"),
    )
    
    period_start = models.DateField(_("início do período"))
    period_end = models.DateField(_("fim do período"))
    
    status = models.CharField(
        _("status"), max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    
    file = models.FileField(_("arquivo"), upload_to="reports/%Y/%m/", blank=True)
    file_size = models.PositiveIntegerField(_("tamanho do arquivo"), default=0)
    
    parameters = models.JSONField(_("parâmetros"), default=dict, blank=True)
    error_message = models.TextField(_("mensagem de erro"), blank=True)
    
    completed_at = models.DateTimeField(_("concluído em"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("relatório")
        verbose_name_plural = _("relatórios")
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.get_report_type_display()} - {self.period_start} a {self.period_end}"


# ==============================================================================
# AUDIT LOG
# ==============================================================================

class AuditLog(TimeStampedUUIDModel):
    """
    Log de auditoria para ações importantes.
    """
    class Action(models.TextChoices):
        CREATE = "create", _("Criação")
        UPDATE = "update", _("Atualização")
        DELETE = "delete", _("Exclusão")
        LOGIN = "login", _("Login")
        LOGOUT = "logout", _("Logout")
        PERMISSION_CHANGE = "permission_change", _("Mudança de permissão")
        STATUS_CHANGE = "status_change", _("Mudança de status")
        PAYMENT = "payment", _("Pagamento")
        EXPORT = "export", _("Exportação")
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name=_("usuário"),
    )
    
    action = models.CharField(
        _("ação"), max_length=30,
        choices=Action.choices,
        db_index=True,
    )
    
    model_name = models.CharField(_("modelo"), max_length=100, db_index=True)
    object_id = models.CharField(_("ID do objeto"), max_length=100, db_index=True)
    object_repr = models.CharField(_("representação do objeto"), max_length=255, blank=True)
    
    # Mudanças
    changes = models.JSONField(_("mudanças"), default=dict, blank=True)
    old_values = models.JSONField(_("valores antigos"), default=dict, blank=True)
    new_values = models.JSONField(_("valores novos"), default=dict, blank=True)
    
    # Contexto
    ip_address = models.GenericIPAddressField(_("IP"), blank=True, null=True)
    user_agent = models.TextField(_("user agent"), blank=True)
    request_path = models.CharField(_("caminho da requisição"), max_length=500, blank=True)
    
    # Estabelecimento relacionado (para isolamento)
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name=_("estabelecimento"),
    )
    
    class Meta:
        verbose_name = _("log de auditoria")
        verbose_name_plural = _("logs de auditoria")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["model_name", "object_id"]),
            models.Index(fields=["establishment", "created_at"]),
            models.Index(fields=["action", "created_at"]),
        ]
    
    def __str__(self):
        return f"{self.get_action_display()} - {self.model_name} #{self.object_id} - {self.user or 'Sistema'}"