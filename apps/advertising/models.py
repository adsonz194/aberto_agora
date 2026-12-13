"""
Modelos de publicidade, banners, anúncios patrocinados e campanhas.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import (
    TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel,
    EstablishmentOwnedTimeStampedModel, PublishableModel, SlugModel, ImageModel,
)
from apps.core.managers import ActiveManager


class AdPlacement(models.TextChoices):
    """Posicionamentos de anúncios na plataforma."""
    HOMEPAGE_HERO = "homepage_hero", _("Hero da Homepage")
    HOMEPAGE_BANNER = "homepage_banner", _("Banner Homepage")
    HOMEPAGE_SIDEBAR = "homepage_sidebar", _("Sidebar Homepage")
    CATEGORY_TOP = "category_top", _("Topo da Categoria")
    CATEGORY_SIDEBAR = "category_sidebar", _("Sidebar Categoria")
    SEARCH_TOP = "search_top", _("Topo da Busca")
    SEARCH_SIDEBAR = "search_sidebar", _("Sidebar Busca")
    ESTABLISHMENT_DETAIL = "establishment_detail", _("Detalhe do Estabelecimento")
    MENU_CATEGORY = "menu_category", _("Categoria do Cardápio")
    MOBILE_INTERSTITIAL = "mobile_interstitial", _("Intersticial Mobile")
    MOBILE_BANNER = "mobile_banner", _("Banner Mobile")


class AdBanner(
    TimeStampedUUIDModel, 
    SoftDeleteModel, 
    PublishableModel, 
    SlugModel, 
    ImageModel
):
    """
    Banners publicitários da plataforma.
    """
    name = models.CharField(_("nome"), max_length=200)
    description = models.TextField(_("descrição"), blank=True)
    
    placement = models.CharField(
        _("posicionamento"), max_length=30,
        choices=AdPlacement.choices,
        db_index=True,
    )
    
    # Link de destino
    url = models.URLField(_("URL de destino"), blank=True)
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ad_banners",
        verbose_name=_("estabelecimento"),
        help_text=_("Se preenchido, link aponta para o estabelecimento"),
    )
    category = models.ForeignKey(
        "establishments.EstablishmentCategory",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ad_banners",
        verbose_name=_("categoria"),
        help_text=_("Se preenchido, link aponta para a categoria"),
    )
    custom_url = models.URLField(_("URL personalizada"), blank=True)
    
    # Período
    starts_at = models.DateTimeField(_("início"), db_index=True)
    ends_at = models.DateTimeField(_("fim"), db_index=True)
    
    # Targeting
    target_cities = models.ManyToManyField(
        "establishments.City",
        blank=True,
        verbose_name=_("cidades alvo"),
    )
    target_categories = models.ManyToManyField(
        "establishments.EstablishmentCategory",
        blank=True,
        verbose_name=_("categorias alvo"),
    )
    target_devices = models.JSONField(
        _("dispositivos alvo"), default=list, blank=True,
        help_text=_("Ex: ['mobile', 'desktop']"),
    )
    
    # Configurações
    is_click_trackable = models.BooleanField(_("rastrear cliques"), default=True)
    open_in_new_tab = models.BooleanField(_("abrir em nova aba"), default=True)
    priority = models.IntegerField(_("prioridade"), default=0, help_text=_("Maior = mais prioridade"))
    
    # Limites
    max_impressions = models.PositiveIntegerField(_("máx. impressões"), null=True, blank=True)
    max_clicks = models.PositiveIntegerField(_("máx. cliques"), null=True, blank=True)
    daily_budget = models.DecimalField(_("orçamento diário"), max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Estatísticas
    impressions_count = models.PositiveIntegerField(_("impressões"), default=0)
    clicks_count = models.PositiveIntegerField(_("cliques"), default=0)
    ctr = models.DecimalField(_("CTR"), max_digits=5, decimal_places=2, default=0)
    
    # Precificação
    pricing_model = models.CharField(
        _("modelo de precificação"), max_length=20,
        choices=[
            ("cpm", _("CPM (por mil impressões)")),
            ("cpc", _("CPC (por clique)")),
            ("cpa", _("CPA (por ação)")),
            ("fixed", _("Valor fixo por período")),
        ],
        default="fixed",
    )
    price = models.DecimalField(_("preço"), max_digits=10, decimal_places=2, default=0)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("banner publicitário")
        verbose_name_plural = _("banners publicitários")
        ordering = ["-priority", "-created_at"]
        indexes = [
            models.Index(fields=["placement", "is_active", "is_deleted", "starts_at", "ends_at"]),
            models.Index(fields=["starts_at", "ends_at"]),
        ]
    
    def __str__(self):
        return f"{self.get_placement_display()} - {self.name}"
    
    @property
    def is_active_now(self):
        now = timezone.now()
        return (self.is_active and not self.is_deleted and 
                self.status == "published" and 
                self.starts_at <= now <= self.ends_at)
    
    @property
    def destination_url(self):
        if self.custom_url:
            return self.custom_url
        if self.establishment:
            return self.establishment.get_absolute_url()
        if self.category:
            return self.category.get_absolute_url()
        return self.url or "#"
    
    def record_impression(self):
        self.impressions_count += 1
        self.save(update_fields=["impressions_count"])
        self._update_ctr()
    
    def record_click(self):
        self.clicks_count += 1
        self.save(update_fields=["clicks_count"])
        self._update_ctr()
    
    def _update_ctr(self):
        if self.impressions_count > 0:
            self.ctr = round((self.clicks_count / self.impressions_count) * 100, 2)
            self.save(update_fields=["ctr"])


class AdCampaign(
    TimeStampedUUIDModel, 
    SoftDeleteModel, 
    PublishableModel, 
    SlugModel
):
    """
    Campanha publicitária (agrupa banners, define orçamento, relatórios).
    """
    name = models.CharField(_("nome"), max_length=200)
    description = models.TextField(_("descrição"), blank=True)
    
    # Anunciante
    advertiser_name = models.CharField(_("nome do anunciante"), max_length=200)
    advertiser_email = models.EmailField(_("email do anunciante"))
    advertiser_phone = models.CharField(_("telefone do anunciante"), max_length=20, blank=True)
    advertiser_company = models.CharField(_("empresa"), max_length=200, blank=True)
    advertiser_cnpj = models.CharField(_("CNPJ"), max_length=18, blank=True)
    
    # Período
    starts_at = models.DateTimeField(_("início"), db_index=True)
    ends_at = models.DateTimeField(_("fim"), db_index=True)
    
    # Orçamento
    total_budget = models.DecimalField(_("orçamento total"), max_digits=10, decimal_places=2)
    daily_budget = models.DecimalField(_("orçamento diário"), max_digits=10, decimal_places=2, null=True, blank=True)
    spent_amount = models.DecimalField(_("valor gasto"), max_digits=10, decimal_places=2, default=0)
    
    # Status
    class Status(models.TextChoices):
        DRAFT = "draft", _("Rascunho")
        PENDING = "pending", _("Pendente de Aprovação")
        APPROVED = "approved", _("Aprovada")
        ACTIVE = "active", _("Ativa")
        PAUSED = "paused", _("Pausada")
        COMPLETED = "completed", _("Concluída")
        REJECTED = "rejected", _("Rejeitada")
        CANCELLED = "cancelled", _("Cancelada")
    
    status = models.CharField(
        _("status"), max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    
    # Banners da campanha
    banners = models.ManyToManyField(
        AdBanner,
        related_name="campaigns",
        blank=True,
        verbose_name=_("banners"),
    )
    
    # Targeting
    target_cities = models.ManyToManyField(
        "establishments.City",
        blank=True,
        verbose_name=_("cidades alvo"),
    )
    target_categories = models.ManyToManyField(
        "establishments.EstablishmentCategory",
        blank=True,
        verbose_name=_("categorias alvo"),
    )
    target_establishments = models.ManyToManyField(
        "establishments.Establishment",
        blank=True,
        verbose_name=_("estabelecimentos alvo"),
    )
    
    # Relatórios
    total_impressions = models.PositiveIntegerField(_("total impressões"), default=0)
    total_clicks = models.PositiveIntegerField(_("total cliques"), default=0)
    total_conversions = models.PositiveIntegerField(_("total conversões"), default=0)
    
    # Notas internas
    internal_notes = models.TextField(_("notas internas"), blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_campaigns",
        verbose_name=_("aprovado por"),
    )
    approved_at = models.DateTimeField(_("aprovado em"), null=True, blank=True)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("campanha publicitária")
        verbose_name_plural = _("campanhas publicitárias")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "starts_at", "ends_at"]),
            models.Index(fields=["advertiser_email"]),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"
    
    @property
    def is_active_now(self):
        now = timezone.now()
        return (self.status == self.Status.ACTIVE and 
                self.starts_at <= now <= self.ends_at)
    
    @property
    def budget_remaining(self):
        return self.total_budget - self.spent_amount
    
    @property
    def overall_ctr(self):
        if self.total_impressions > 0:
            return round((self.total_clicks / self.total_impressions) * 100, 2)
        return 0


class SponsoredListing(TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel):
    """
    Estabelecimento patrocinado (aparece no topo das buscas/categorias).
    """
    class Placement(models.TextChoices):
        SEARCH_TOP = "search_top", _("Topo da Busca")
        CATEGORY_TOP = "category_top", _("Topo da Categoria")
        HOMEPAGE_FEATURED = "homepage_featured", _("Destaque Homepage")
        RELATED = "related", _("Relacionados")
    
    placement = models.CharField(
        _("posicionamento"), max_length=20,
        choices=Placement.choices,
        db_index=True,
    )
    
    # Período
    starts_at = models.DateTimeField(_("início"), db_index=True)
    ends_at = models.DateTimeField(_("fim"), db_index=True)
    
    # Prioridade (para ordenação entre múltiplos patrocinados)
    priority = models.IntegerField(_("prioridade"), default=0)
    
    # Configurações
    badge_text = models.CharField(_("texto do badge"), max_length=20, default="Patrocinado")
    badge_color = models.CharField(_("cor do badge"), max_length=7, default="#FFD700")
    
    # Limites
    max_impressions = models.PositiveIntegerField(_("máx. impressões"), null=True, blank=True)
    impressions_count = models.PositiveIntegerField(_("impressões"), default=0)
    clicks_count = models.PositiveIntegerField(_("cliques"), default=0)
    
    # Precificação
    price = models.DecimalField(_("preço"), max_digits=10, decimal_places=2)
    pricing_model = models.CharField(
        _("modelo"), max_length=10,
        choices=[("fixed", "Fixo"), ("cpm", "CPM"), ("cpc", "CPC")],
        default="fixed",
    )
    
    # Status
    is_active = models.BooleanField(_("ativo"), default=True)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("estabelecimento patrocinado")
        verbose_name_plural = _("estabelecimentos patrocinados")
        ordering = ["establishment", "-priority", "-starts_at"]
        indexes = [
            models.Index(fields=["placement", "is_active", "is_deleted", "starts_at", "ends_at"]),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.get_placement_display()}"
    
    @property
    def is_active_now(self):
        now = timezone.now()
        return (self.is_active and not self.is_deleted and 
                self.starts_at <= now <= self.ends_at)


class AdClick(TimeStampedUUIDModel):
    """
    Registro de cliques em anúncios (para relatórios).
    """
    banner = models.ForeignKey(
        AdBanner,
        on_delete=models.CASCADE,
        related_name="clicks",
        verbose_name=_("banner"),
    )
    campaign = models.ForeignKey(
        AdCampaign,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clicks",
        verbose_name=_("campanha"),
    )
    sponsored_listing = models.ForeignKey(
        SponsoredListing,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clicks",
        verbose_name=_("patrocinado"),
    )
    
    session_key = models.CharField(_("chave da sessão"), max_length=40, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ad_clicks",
        verbose_name=_("usuário"),
    )
    ip_address = models.GenericIPAddressField(_("IP"))
    user_agent = models.TextField(_("user agent"))
    referrer = models.URLField(_("referrer"), blank=True)
    landing_page = models.URLField(_("página de destino"))
    
    # Geolocalização aproximada
    city = models.CharField(_("cidade"), max_length=100, blank=True)
    state = models.CharField(_("estado"), max_length=2, blank=True)
    country = models.CharField(_("país"), max_length=2, default="BR")
    
    # Dispositivo
    device_type = models.CharField(_("tipo de dispositivo"), max_length=20, blank=True)
    browser = models.CharField(_("navegador"), max_length=50, blank=True)
    os = models.CharField(_("sistema operacional"), max_length=50, blank=True)
    
    class Meta:
        verbose_name = _("clique em anúncio")
        verbose_name_plural = _("cliques em anúncios")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["banner", "created_at"]),
            models.Index(fields=["campaign", "created_at"]),
            models.Index(fields=["session_key"]),
        ]
    
    def __str__(self):
        return f"Clique em {self.banner or self.campaign or self.sponsored_listing}"


class AdImpression(TimeStampedUUIDModel):
    """
    Registro de impressões de anúncios (para relatórios).
    """
    banner = models.ForeignKey(
        AdBanner,
        on_delete=models.CASCADE,
        related_name="impressions",
        verbose_name=_("banner"),
    )
    campaign = models.ForeignKey(
        AdCampaign,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="impressions",
        verbose_name=_("campanha"),
    )
    sponsored_listing = models.ForeignKey(
        SponsoredListing,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="impressions",
        verbose_name=_("patrocinado"),
    )
    
    session_key = models.CharField(_("chave da sessão"), max_length=40, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ad_impressions",
        verbose_name=_("usuário"),
    )
    ip_address = models.GenericIPAddressField(_("IP"))
    user_agent = models.TextField(_("user agent"))
    page_url = models.URLField(_("página"))
    
    class Meta:
        verbose_name = _("impressão de anúncio")
        verbose_name_plural = _("impressões de anúncios")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["banner", "created_at"]),
            models.Index(fields=["campaign", "created_at"]),
            models.Index(fields=["session_key"]),
        ]
    
    def __str__(self):
        return f"Impressão de {self.banner or self.campaign or self.sponsored_listing}"