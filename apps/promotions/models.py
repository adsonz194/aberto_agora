"""
Modelos de promoções, descontos e campanhas promocionais.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import (
    TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel,
    EstablishmentOwnedTimeStampedModel, OrderedModel, PublishableModel,
    SlugModel, ImageModel, MetaTagsModel,
)
from apps.core.managers import ActiveManager, EstablishmentManager


class Promotion(
    TimeStampedUUIDModel, 
    SoftDeleteModel, 
    EstablishmentOwnedModel, 
    OrderedModel, 
    PublishableModel, 
    SlugModel, 
    ImageModel, 
    MetaTagsModel
):
    """
    Promoção/Desconto do estabelecimento.
    """
    class Type(models.TextChoices):
        PERCENTAGE = "percentage", _("Desconto percentual")
        FIXED_AMOUNT = "fixed_amount", _("Desconto valor fixo")
        BUY_X_GET_Y = "buy_x_get_y", _("Compre X leve Y")
        FREE_DELIVERY = "free_delivery", _("Frete grátis")
        COMBO = "combo", _("Combo/Kit promocional")
        GIFT = "gift", _("Brinde")
        HAPPY_HOUR = "happy_hour", _("Happy Hour")
    
    class Scope(models.TextChoices):
        ALL_PRODUCTS = "all_products", _("Todos os produtos")
        CATEGORIES = "categories", _("Categorias específicas")
        PRODUCTS = "products", _("Produtos específicos")
        MIN_ORDER = "min_order", _("Pedidos acima de valor")
    
    name = models.CharField(_("nome"), max_length=200, db_index=True)
    description = models.TextField(_("descrição"), blank=True)
    short_description = models.CharField(_("descrição curta"), max_length=255, blank=True)
    
    promo_type = models.CharField(
        _("tipo"), max_length=20,
        choices=Type.choices,
        default=Type.PERCENTAGE,
    )
    scope = models.CharField(
        _("escopo"), max_length=20,
        choices=Scope.choices,
        default=Scope.PRODUCTS,
    )
    
    # Valor do desconto
    discount_percentage = models.DecimalField(
        _("desconto (%)"), max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    discount_amount = models.DecimalField(
        _("desconto (R$)"), max_digits=10, decimal_places=2, default=0,
    )
    
    # Para Buy X Get Y
    buy_quantity = models.PositiveIntegerField(_("compre (qtd)"), default=1)
    get_quantity = models.PositiveIntegerField(_("leve (qtd)"), default=1)
    get_discount_percentage = models.DecimalField(
        _("desconto no item grátis (%)"), max_digits=5, decimal_places=2, default=100,
    )
    
    # Para valor mínimo
    min_order_value = models.DecimalField(
        _("valor mínimo do pedido"), max_digits=10, decimal_places=2, default=0,
    )
    
    # Produtos/Categorias aplicáveis
    products = models.ManyToManyField(
        "products.Product",
        related_name="promotions",
        blank=True,
        verbose_name=_("produtos"),
    )
    categories = models.ManyToManyField(
        "categories.Category",
        related_name="promotions",
        blank=True,
        verbose_name=_("categorias"),
    )
    
    # Período de validade
    valid_from = models.DateTimeField(_("válido de"), db_index=True)
    valid_until = models.DateTimeField(_("válido até"), db_index=True)
    
    # Restrições de tempo (ex: Happy Hour 18h-20h)
    time_restriction_enabled = models.BooleanField(_("restrição de horário"), default=False)
    time_restriction_start = models.TimeField(_("início do horário"), null=True, blank=True)
    time_restriction_end = models.TimeField(_("fim do horário"), null=True, blank=True)
    time_restriction_weekdays = models.JSONField(
        _("dias da semana"), default=list, blank=True,
        help_text=_("Lista de dias (0=Segunda, 6=Domingo)"),
    )
    
    # Limites
    max_uses_total = models.PositiveIntegerField(_("máximo de usos total"), null=True, blank=True)
    max_uses_per_customer = models.PositiveIntegerField(_("máximo por cliente"), default=1)
    uses_count = models.PositiveIntegerField(_("usos realizados"), default=0)
    
    # Código promocional (opcional)
    promo_code = models.CharField(_("código promocional"), max_length=50, unique=True, blank=True)
    is_code_required = models.BooleanField(_("exige código"), default=False)
    
    # Destaque
    is_featured = models.BooleanField(_("destaque na homepage"), default=False)
    badge_text = models.CharField(_("texto do badge"), max_length=30, blank=True, default="PROMO")
    badge_color = models.CharField(_("cor do badge"), max_length=7, default="#FFD700")
    
    # Configurações
    combine_with_other_promos = models.BooleanField(_("combinável com outras promoções"), default=False)
    requires_authentication = models.BooleanField(_("exige login"), default=False)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("promoção")
        verbose_name_plural = _("promoções")
        ordering = ["establishment", "-is_featured", "order", "-valid_from"]
        indexes = [
            models.Index(fields=["establishment", "is_active", "is_deleted", "valid_from", "valid_until"]),
            models.Index(fields=["promo_code"]),
            models.Index(fields=["valid_from", "valid_until"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["establishment", "slug"],
                name="unique_promo_slug_per_establishment",
                condition=models.Q(is_deleted=False),
            ),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.name}"
    
    @property
    def is_currently_valid(self):
        """Verifica se a promoção é válida agora."""
        now = timezone.now()
        if not self.is_active or self.is_deleted:
            return False
        if self.status != "published":
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.max_uses_total and self.uses_count >= self.max_uses_total:
            return False
        return True
    
    @property
    def is_time_valid_now(self):
        """Verifica restrição de horário."""
        if not self.time_restriction_enabled:
            return True
        
        now = timezone.localtime(now)
        current_time = now.time()
        current_weekday = now.weekday()
        
        # Verificar dia da semana
        if self.time_restriction_weekdays and current_weekday not in self.time_restriction_weekdays:
            return False
        
        # Verificar horário
        if self.time_restriction_start and self.time_restriction_end:
            if self.time_restriction_start <= self.time_restriction_end:
                return self.time_restriction_start <= current_time <= self.time_restriction_end
            else:
                # Atravessa meia-noite
                return current_time >= self.time_restriction_start or current_time <= self.time_restriction_end
        
        return True
    
    def is_valid_for_order(self, order_items, order_subtotal, customer=None):
        """Verifica se promoção é válida para um pedido."""
        if not self.is_currently_valid or not self.is_time_valid_now:
            return False, "Promoção não está válida no momento"
        
        # Verificar valor mínimo
        if self.min_order_value and order_subtotal < self.min_order_value:
            return False, f"Valor mínimo: R$ {self.min_order_value}"
        
        # Verificar escopo
        if self.scope == self.Scope.PRODUCTS:
            product_ids = set(item.product_id for item in order_items)
            promo_product_ids = set(self.products.values_list("id", flat=True))
            if not product_ids & promo_product_ids:
                return False, "Nenhum produto da promoção no pedido"
        
        elif self.scope == self.Scope.CATEGORIES:
            # Verificar se algum item pertence às categorias
            promo_category_ids = set(self.categories.values_list("id", flat=True))
            has_category = False
            for item in order_items:
                if item.product.category_id in promo_category_ids:
                    has_category = True
                    break
                # Verificar categorias pai
                cat = item.product.category
                while cat:
                    if cat.id in promo_category_ids:
                        has_category = True
                        break
                    cat = cat.parent
                if has_category:
                    break
            if not has_category:
                return False, "Nenhum produto das categorias da promoção no pedido"
        
        # Verificar uso por cliente
        if customer and self.max_uses_per_customer:
            from apps.promotions.models import PromotionUsage
            customer_uses = PromotionUsage.objects.filter(
                promotion=self, customer=customer
            ).count()
            if customer_uses >= self.max_uses_per_customer:
                return False, "Limite de uso por cliente atingido"
        
        return True, ""


class PromotionUsage(TimeStampedUUIDModel):
    """
    Registro de uso de uma promoção.
    """
    promotion = models.ForeignKey(
        Promotion,
        on_delete=models.CASCADE,
        related_name="usages",
        verbose_name=_("promoção"),
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="promotion_usages",
        verbose_name=_("cliente"),
    )
    session_key = models.CharField(_("chave da sessão"), max_length=40, blank=True)
    order_reference = models.CharField(_("referência do pedido"), max_length=100, blank=True)
    discount_applied = models.DecimalField(_("desconto aplicado"), max_digits=10, decimal_places=2)
    
    class Meta:
        verbose_name = _("uso de promoção")
        verbose_name_plural = _("usos de promoção")
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.promotion.name} - {self.customer or self.session_key}"


class PromotionCampaign(TimeStampedUUIDModel, SoftDeleteModel, PublishableModel, SlugModel, MetaTagsModel):
    """
    Campanha promocional da plataforma (ex: Festival de Hambúrgueres, Black Friday).
    """
    name = models.CharField(_("nome"), max_length=200)
    description = models.TextField(_("descrição"), blank=True)
    image = models.ImageField(_("imagem/banner"), upload_to="campaigns/%Y/%m/", blank=True)
    
    # Período
    starts_at = models.DateTimeField(_("início"), db_index=True)
    ends_at = models.DateTimeField(_("fim"), db_index=True)
    
    # Participação
    establishments = models.ManyToManyField(
        "establishments.Establishment",
        related_name="promotion_campaigns",
        blank=True,
        verbose_name=_("estabelecimentos participantes"),
    )
    categories = models.ManyToManyField(
        "establishments.EstablishmentCategory",
        related_name="promotion_campaigns",
        blank=True,
        verbose_name=_("categorias participantes"),
    )
    
    # Configurações
    is_featured = models.BooleanField(_("destaque na homepage"), default=False)
    auto_apply_to_all = models.BooleanField(_("aplicar a todos estabelecimentos"), default=False)
    max_establishments = models.PositiveIntegerField(_("máx. estabelecimentos"), null=True, blank=True)
    
    # Estatísticas
    views_count = models.PositiveIntegerField(_("visualizações"), default=0)
    clicks_count = models.PositiveIntegerField(_("cliques"), default=0)
    participations_count = models.PositiveIntegerField(_("participações"), default=0)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("campanha promocional")
        verbose_name_plural = _("campanhas promocionais")
        ordering = ["-starts_at"]
    
    def __str__(self):
        return self.name
    
    @property
    def is_active_now(self):
        now = timezone.now()
        return (self.is_active and not self.is_deleted and 
                self.status == "published" and 
                self.starts_at <= now <= self.ends_at)


# ==============================================================================
# CUPONS DE DESCONTO (para consumidores)
# ==============================================================================

class Coupon(TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel):
    """
    Cupom de desconto para consumidores.
    """
    class Type(models.TextChoices):
        PERCENTAGE = "percentage", _("Percentual")
        FIXED = "fixed", _("Valor fixo")
        FREE_DELIVERY = "free_delivery", _("Frete grátis")
    
    code = models.CharField(_("código"), max_length=50, unique=True, db_index=True)
    name = models.CharField(_("nome"), max_length=100)
    description = models.TextField(_("descrição"), blank=True)
    
    coupon_type = models.CharField(
        _("tipo"), max_length=20,
        choices=Type.choices,
        default=Type.PERCENTAGE,
    )
    
    discount_percentage = models.DecimalField(
        _("desconto (%)"), max_digits=5, decimal_places=2, default=0,
    )
    discount_amount = models.DecimalField(
        _("desconto (R$)"), max_digits=10, decimal_places=2, default=0,
    )
    max_discount_amount = models.DecimalField(
        _("desconto máximo (R$)"), max_digits=10, decimal_places=2, null=True, blank=True,
    )
    
    min_order_value = models.DecimalField(
        _("valor mínimo"), max_digits=10, decimal_places=2, default=0,
    )
    
    valid_from = models.DateTimeField(_("válido de"))
    valid_until = models.DateTimeField(_("válido até"))
    
    max_uses = models.PositiveIntegerField(_("máximo de usos"), null=True, blank=True)
    max_uses_per_customer = models.PositiveIntegerField(_("máximo por cliente"), default=1)
    uses_count = models.PositiveIntegerField(_("usos"), default=0)
    
    is_active = models.BooleanField(_("ativo"), default=True)
    is_public = models.BooleanField(_("público"), default=False)
    
    # Restrições
    applicable_products = models.ManyToManyField(
        "products.Product",
        blank=True,
        verbose_name=_("produtos aplicáveis"),
    )
    applicable_categories = models.ManyToManyField(
        "categories.Category",
        blank=True,
        verbose_name=_("categorias aplicáveis"),
    )
    first_order_only = models.BooleanField(_("apenas primeira compra"), default=False)
    
    class Meta:
        verbose_name = _("cupom")
        verbose_name_plural = _("cupons")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["establishment", "code"],
                name="unique_coupon_code_per_establishment",
                condition=models.Q(is_deleted=False),
            ),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.code}"
    
    @property
    def is_valid(self):
        now = timezone.now()
        if not self.is_active or self.is_deleted:
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.max_uses and self.uses_count >= self.max_uses:
            return False
        return True