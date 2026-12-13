"""
Modelos de planos, assinaturas e pagamentos.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import (
    TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel,
    PublishableModel, SlugModel,
)
from apps.core.managers import ActiveManager, EstablishmentManager


class Plan(TimeStampedUUIDModel, SoftDeleteModel, PublishableModel, SlugModel):
    """
    Planos de assinatura da plataforma.
    Configuráveis via admin - não hardcoded.
    """
    class Tier(models.TextChoices):
        BASIC = "basic", _("Básico")
        PROFESSIONAL = "professional", _("Profissional")
        PREMIUM = "premium", _("Premium")
        CUSTOM = "custom", _("Personalizado")
    
    class BillingPeriod(models.TextChoices):
        MONTHLY = "monthly", _("Mensal")
        QUARTERLY = "quarterly", _("Trimestral")
        SEMI_ANNUAL = "semi_annual", _("Semestral")
        ANNUAL = "annual", _("Anual")
    
    name = models.CharField(_("nome"), max_length=100)
    tier = models.CharField(
        _("nível"), max_length=20,
        choices=Tier.choices,
        default=Tier.BASIC,
        db_index=True,
    )
    description = models.TextField(_("descrição"), blank=True)
    short_description = models.CharField(_("descrição curta"), max_length=255, blank=True)
    
    # Preços
    price = models.DecimalField(
        _("preço"), max_digits=10, decimal_places=2,
        help_text=_("Preço regular"),
    )
    promotional_price = models.DecimalField(
        _("preço promocional"), max_digits=10, decimal_places=2, null=True, blank=True,
    )
    promotional_valid_until = models.DateTimeField(_("promoção válida até"), null=True, blank=True)
    
    billing_period = models.CharField(
        _("período de cobrança"), max_length=20,
        choices=BillingPeriod.choices,
        default=BillingPeriod.MONTHLY,
    )
    
    # Recursos (features)
    features = models.JSONField(
        _("recursos"), default=dict, blank=True,
        help_text=_("Lista de recursos incluídos no plano"),
    )
    
    # Limites
    max_products = models.PositiveIntegerField(_("máx. produtos"), null=True, blank=True)
    max_categories = models.PositiveIntegerField(_("máx. categorias"), null=True, blank=True)
    max_images = models.PositiveIntegerField(_("máx. imagens"), null=True, blank=True)
    max_promotions = models.PositiveIntegerField(_("máx. promoções simultâneas"), null=True, blank=True)
    max_establishments = models.PositiveIntegerField(_("máx. estabelecimentos"), default=1)
    
    # Benefícios de visibilidade
    is_featured_in_homepage = models.BooleanField(_("destaque na homepage"), default=False)
    is_featured_in_category = models.BooleanField(_("destaque na categoria"), default=False)
    priority_in_search = models.IntegerField(_("prioridade na busca"), default=0)
    badge_text = models.CharField(_("badge"), max_length=30, blank=True)
    badge_color = models.CharField(_("cor do badge"), max_length=7, default="#8B0000")
    
    # Analytics
    includes_analytics = models.BooleanField(_("inclui analytics"), default=False)
    includes_detailed_reports = models.BooleanField(_("inclui relatórios detalhados"), default=False)
    
    # Suporte
    support_level = models.CharField(
        _("nível de suporte"), max_length=20,
        choices=[
            ("email", _("Email")),
            ("priority_email", _("Email prioritário")),
            ("phone", _("Telefone")),
            ("dedicated", _("Gerente dedicado")),
        ],
        default="email",
    )
    
    # Configurações
    trial_days = models.PositiveIntegerField(_("dias de teste grátis"), default=0)
    setup_fee = models.DecimalField(_("taxa de adesão"), max_digits=10, decimal_places=2, default=0)
    is_popular = models.BooleanField(_("popular"), default=False)
    display_order = models.PositiveIntegerField(_("ordem de exibição"), default=0)
    
    # Integração com provedor de pagamento
    external_id = models.CharField(_("ID externo"), max_length=100, blank=True, help_text=_("ID no Stripe/MercadoPago/Asaas"))
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("plano")
        verbose_name_plural = _("planos")
        ordering = ["tier", "display_order", "price"]
        indexes = [
            models.Index(fields=["tier", "is_active", "is_deleted"]),
        ]
    
    def __str__(self):
        return f"{self.get_tier_display()} - R$ {self.price}/{self.get_billing_period_display()}"
    
    @property
    def current_price(self):
        if (self.promotional_price and 
            self.promotional_valid_until and 
            self.promotional_valid_until > timezone.now()):
            return self.promotional_price
        return self.price
    
    @property
    def monthly_price(self):
        """Converte para preço mensal equivalente."""
        period_multipliers = {
            "monthly": 1,
            "quarterly": 1/3,
            "semi_annual": 1/6,
            "annual": 1/12,
        }
        return round(self.current_price * period_multipliers.get(self.billing_period, 1), 2)
    
    def get_features_list(self):
        """Retorna lista de features para exibição."""
        default_features = {
            "basic": [
                "Página exclusiva do estabelecimento",
                "Cardápio digital completo",
                "Fotos dos produtos",
                "Descrições e preços",
                "Botão de WhatsApp para pedidos",
                "Presença nas buscas e categorias",
            ],
            "professional": [
                "Todos os recursos do Básico",
                "Destaque nas categorias",
                "Participação em campanhas promocionais",
                "Estatísticas de visualizações e cliques",
                "Maior exposição na plataforma",
            ],
            "premium": [
                "Todos os recursos do Profissional",
                "Espaço de destaque na página inicial",
                "Banners promocionais (conforme disponibilidade)",
                "Prioridade nas campanhas de divulgação",
                "Relatório mensal de desempenho",
            ],
        }
        return default_features.get(self.tier, [])


class Subscription(TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel):
    """
    Assinatura de um estabelecimento a um plano.
    """
    class Status(models.TextChoices):
        PENDING = "pending", _("Pendente")
        TRIALING = "trialing", _("Em teste grátis")
        ACTIVE = "active", _("Ativa")
        PAST_DUE = "past_due", _("Atrasada/Vencida")
        CANCELLED = "cancelled", _("Cancelada")
        EXPIRED = "expired", _("Expirada")
        SUSPENDED = "suspended", _("Suspensa")
    
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
        verbose_name=_("plano"),
    )
    
    status = models.CharField(
        _("status"), max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    
    # Período
    starts_at = models.DateTimeField(_("início"), db_index=True)
    ends_at = models.DateTimeField(_("fim"), db_index=True)
    trial_ends_at = models.DateTimeField(_("fim do teste"), null=True, blank=True)
    
    # Cobrança
    billing_period = models.CharField(
        _("período de cobrança"), max_length=20,
        choices=Plan.BillingPeriod.choices,
    )
    amount_paid = models.DecimalField(_("valor pago"), max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(_("moeda"), max_length=3, default="BRL")
    
    # Renovação
    auto_renew = models.BooleanField(_("renovação automática"), default=True)
    cancelled_at = models.DateTimeField(_("cancelada em"), null=True, blank=True)
    cancellation_reason = models.TextField(_("motivo do cancelamento"), blank=True)
    
    # Próxima cobrança
    next_billing_date = models.DateTimeField(_("próxima cobrança"), null=True, blank=True)
    last_billing_date = models.DateTimeField(_("última cobrança"), null=True, blank=True)
    failed_billing_attempts = models.PositiveIntegerField(_("tentativas de cobrança falhadas"), default=0)
    
    # Provedor de pagamento
    payment_provider = models.CharField(_("provedor de pagamento"), max_length=50, blank=True)
    external_subscription_id = models.CharField(_("ID externo"), max_length=200, blank=True)
    external_customer_id = models.CharField(_("ID do cliente externo"), max_length=200, blank=True)
    
    # Notas
    notes = models.TextField(_("notas"), blank=True)
    metadata = models.JSONField(_("metadados"), default=dict, blank=True)
    
    objects = EstablishmentManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("assinatura")
        verbose_name_plural = _("assinaturas")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["establishment", "status"]),
            models.Index(fields=["status", "ends_at"]),
            models.Index(fields=["next_billing_date"]),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.plan.name} ({self.get_status_display()})"
    
    @property
    def is_active(self):
        now = timezone.now()
        return (
            self.status == self.Status.ACTIVE and
            not self.is_deleted and
            self.starts_at <= now <= self.ends_at
        )
    
    @property
    def is_trialing(self):
        now = timezone.now()
        return (
            self.status == self.Status.TRIALING and
            self.trial_ends_at and
            now < self.trial_ends_at
        )
    
    @property
    def is_past_due(self):
        return self.status == self.Status.PAST_DUE
    
    @property
    def days_remaining(self):
        now = timezone.now()
        if self.ends_at > now:
            return (self.ends_at - now).days
        return 0
    
    @property
    def trial_days_remaining(self):
        if self.trial_ends_at:
            now = timezone.now()
            if self.trial_ends_at > now:
                return (self.trial_ends_at - now).days
        return 0
    
    def activate(self):
        self.status = self.Status.ACTIVE
        self.starts_at = timezone.now()
        # Calcular fim baseado no período
        self._calculate_ends_at()
        self.save(update_fields=["status", "starts_at", "ends_at", "next_billing_date"])
    
    def start_trial(self, days=None):
        self.status = self.Status.TRIALING
        trial_days = days or self.plan.trial_days
        self.trial_ends_at = timezone.now() + timezone.timedelta(days=trial_days)
        self.save(update_fields=["status", "trial_ends_at"])
    
    def cancel(self, reason="", immediate=False):
        self.status = self.Status.CANCELLED
        self.cancelled_at = timezone.now()
        self.cancellation_reason = reason
        self.auto_renew = False
        if immediate:
            self.ends_at = timezone.now()
        self.save(update_fields=["status", "cancelled_at", "cancellation_reason", "auto_renew", "ends_at"])
    
    def renew(self):
        """Renova a assinatura para o próximo período."""
        if self.ends_at:
            self.starts_at = self.ends_at
        else:
            self.starts_at = timezone.now()
        self._calculate_ends_at()
        self.status = self.Status.ACTIVE
        self.failed_billing_attempts = 0
        self.last_billing_date = timezone.now()
        self.save(update_fields=["status", "starts_at", "ends_at", "next_billing_date", "last_billing_date", "failed_billing_attempts"])
    
    def _calculate_ends_at(self):
        """Calcula data de fim baseada no período de cobrança."""
        from dateutil.relativedelta import relativedelta
        
        period_map = {
            "monthly": relativedelta(months=1),
            "quarterly": relativedelta(months=3),
            "semi_annual": relativedelta(months=6),
            "annual": relativedelta(years=1),
        }
        
        delta = period_map.get(self.billing_period, relativedelta(months=1))
        self.ends_at = self.starts_at + delta
        self.next_billing_date = self.ends_at


class Payment(TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel):
    """
    Registro de pagamentos de assinaturas.
    """
    class Status(models.TextChoices):
        PENDING = "pending", _("Pendente")
        PROCESSING = "processing", _("Processando")
        COMPLETED = "completed", _("Concluído")
        FAILED = "failed", _("Falhou")
        REFUNDED = "refunded", _("Reembolsado")
        PARTIAL_REFUND = "partial_refund", _("Reembolso parcial")
        DISPUTED = "disputed", _("Contestado")
    
    class Type(models.TextChoices):
        SUBSCRIPTION = "subscription", _("Assinatura")
        SETUP_FEE = "setup_fee", _("Taxa de adesão")
        UPGRADE = "upgrade", _("Upgrade de plano")
        ADVERTISING = "advertising", _("Publicidade")
        MANUAL = "manual", _("Manual")
    
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name=_("assinatura"),
    )
    
    payment_type = models.CharField(
        _("tipo"), max_length=20,
        choices=Type.choices,
        default=Type.SUBSCRIPTION,
    )
    
    status = models.CharField(
        _("status"), max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    
    amount = models.DecimalField(_("valor"), max_digits=10, decimal_places=2)
    currency = models.CharField(_("moeda"), max_length=3, default="BRL")
    net_amount = models.DecimalField(_("valor líquido"), max_digits=10, decimal_places=2, default=0)
    fee_amount = models.DecimalField(_("taxa"), max_digits=10, decimal_places=2, default=0)
    
    # Provedor
    payment_provider = models.CharField(_("provedor"), max_length=50)
    external_payment_id = models.CharField(_("ID externo"), max_length=200, unique=True, db_index=True)
    external_customer_id = models.CharField(_("ID cliente externo"), max_length=200, blank=True)
    
    # Método
    payment_method = models.CharField(_("método"), max_length=50, blank=True)
    payment_method_details = models.JSONField(_("detalhes do método"), default=dict, blank=True)
    
    # Datas
    paid_at = models.DateTimeField(_("pago em"), null=True, blank=True)
    failed_at = models.DateTimeField(_("falhou em"), null=True, blank=True)
    refunded_at = models.DateTimeField(_("reembolsado em"), null=True, blank=True)
    
    # Metadados
    description = models.TextField(_("descrição"), blank=True)
    metadata = models.JSONField(_("metadados"), default=dict, blank=True)
    failure_reason = models.TextField(_("motivo da falha"), blank=True)
    
    # Invoice
    invoice_url = models.URLField(_("URL da nota fiscal"), blank=True)
    invoice_number = models.CharField(_("número da nota"), max_length=100, blank=True)
    
    objects = EstablishmentManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("pagamento")
        verbose_name_plural = _("pagamentos")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["establishment", "status"]),
            models.Index(fields=["external_payment_id"]),
            models.Index(fields=["payment_provider", "status"]),
        ]
    
    def __str__(self):
        return f"Pagamento {self.external_payment_id} - R$ {self.amount} ({self.get_status_display()})"
    
    def mark_completed(self):
        self.status = self.Status.COMPLETED
        self.paid_at = timezone.now()
        self.save(update_fields=["status", "paid_at"])
        
        # Atualizar assinatura se vinculada
        if self.subscription and self.subscription.status in [Subscription.Status.PENDING, Subscription.Status.TRIALING]:
            self.subscription.activate()
        elif self.subscription and self.subscription.status == Subscription.Status.PAST_DUE:
            self.subscription.renew()
    
    def mark_failed(self, reason=""):
        self.status = self.Status.FAILED
        self.failed_at = timezone.now()
        self.failure_reason = reason
        self.save(update_fields=["status", "failed_at", "failure_reason"])
        
        if self.subscription:
            self.subscription.failed_billing_attempts += 1
            if self.subscription.failed_billing_attempts >= 3:
                self.subscription.status = Subscription.Status.PAST_DUE
            self.subscription.save(update_fields=["failed_billing_attempts", "status"])


class Invoice(TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel):
    """
    Notas fiscais/faturas geradas.
    """
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
        verbose_name=_("assinatura"),
    )
    payment = models.OneToOneField(
        Payment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoice",
        verbose_name=_("pagamento"),
    )
    
    number = models.CharField(_("número"), max_length=100, unique=True)
    series = models.CharField(_("série"), max_length=20, default="1")
    
    issue_date = models.DateTimeField(_("data de emissão"), default=timezone.now)
    due_date = models.DateTimeField(_("data de vencimento"))
    
    total_amount = models.DecimalField(_("valor total"), max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(_("valor dos impostos"), max_digits=10, decimal_places=2, default=0)
    
    status = models.CharField(
        _("status"), max_length=20,
        choices=[
            ("draft", "Rascunho"),
            ("issued", "Emitida"),
            ("sent", "Enviada"),
            ("paid", "Paga"),
            ("overdue", "Vencida"),
            ("cancelled", "Cancelada"),
        ],
        default="draft",
    )
    
    # Arquivos
    pdf_file = models.FileField(_("PDF"), upload_to="invoices/%Y/%m/", blank=True)
    xml_file = models.FileField(_("XML"), upload_to="invoices/xml/%Y/%m/", blank=True)
    
    # Provedor fiscal
    fiscal_provider = models.CharField(_("provedor fiscal"), max_length=50, blank=True)
    external_invoice_id = models.CharField(_("ID externo"), max_length=200, blank=True)
    access_key = models.CharField(_("chave de acesso"), max_length=44, blank=True)
    
    class Meta:
        verbose_name = _("nota fiscal")
        verbose_name_plural = _("notas fiscais")
        ordering = ["-issue_date"]
        indexes = [
            models.Index(fields=["establishment", "status"]),
            models.Index(fields=["number"]),
        ]
    
    def __str__(self):
        return f"NFS-e {self.number} - R$ {self.total_amount}"