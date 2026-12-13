"""
Modelos de produtos, adicionais, imagens e variações.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.core.models import (
    TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel,
    EstablishmentOwnedTimeStampedModel, OrderedModel, PublishableModel,
    SlugModel, ImageModel, MetaTagsModel,
)
from apps.core.managers import ActiveManager, EstablishmentManager, EstablishmentPublishedManager


class Product(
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
    Produto do cardápio.
    """
    class Status(models.TextChoices):
        DRAFT = "draft", _("Rascunho")
        ACTIVE = "active", _("Ativo")
        INACTIVE = "inactive", _("Inativo/Indisponível")
        DISCONTINUED = "discontinued", _("Descontinuado")
    
    name = models.CharField(_("nome"), max_length=200, db_index=True)
    description = models.TextField(_("descrição"), blank=True)
    short_description = models.CharField(_("descrição curta"), max_length=255, blank=True)
    
    # Preço (usando Decimal para precisão financeira)
    price = models.DecimalField(
        _("preço"), max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    promotional_price = models.DecimalField(
        _("preço promocional"), max_digits=10, decimal_places=2,
        null=True, blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text=_("Preço promocional (opcional)"),
    )
    promotional_price_valid_until = models.DateTimeField(
        _("promoção válida até"), null=True, blank=True,
    )
    
    # Categoria do cardápio
    category = models.ForeignKey(
        "categories.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name=_("categoria do cardápio"),
    )
    
    # Atributos/Variações
    attributes = models.ManyToManyField(
        "categories.ProductAttribute",
        through="ProductAttributeValue",
        blank=True,
        verbose_name=_("atributos"),
    )
    
    # Configurações
    is_available = models.BooleanField(_("disponível"), default=True, db_index=True)
    is_featured = models.BooleanField(_("destaque"), default=False)
    is_bestseller = models.BooleanField(_("mais vendido"), default=False)
    is_new = models.BooleanField(_("novidade"), default=False)
    is_vegetarian = models.BooleanField(_("vegetariano"), default=False)
    is_vegan = models.BooleanField(_("vegano"), default=False)
    is_gluten_free = models.BooleanField(_("sem glúten"), default=False)
    spicy_level = models.PositiveIntegerField(_("nível de pimenta"), default=0, validators=[MaxValueValidator(5)])
    
    # Tempo de preparo
    prep_time_min = models.PositiveIntegerField(_("tempo mínimo preparo (min)"), default=10)
    prep_time_max = models.PositiveIntegerField(_("tempo máximo preparo (min)"), default=20)
    
    # Nutricional (opcional)
    calories = models.PositiveIntegerField(_("calorias"), null=True, blank=True)
    protein = models.DecimalField(_("proteínas (g)"), max_digits=6, decimal_places=2, null=True, blank=True)
    carbs = models.DecimalField(_("carboidratos (g)"), max_digits=6, decimal_places=2, null=True, blank=True)
    fat = models.DecimalField(_("gorduras (g)"), max_digits=6, decimal_places=2, null=True, blank=True)
    
    # Alérgenos
    allergens = models.JSONField(_("alérgenos"), default=list, blank=True, help_text=_("Lista de alérgenos"))
    
    # Estatísticas
    views_count = models.PositiveIntegerField(_("visualizações"), default=0)
    orders_count = models.PositiveIntegerField(_("pedidos"), default=0)
    
    # Promoções
    promotions = models.ManyToManyField(
        "promotions.Promotion",
        related_name="products",
        blank=True,
        verbose_name=_("promoções"),
    )
    
    objects = ActiveManager()
    all_objects = models.Manager()
    published = EstablishmentPublishedManager()
    
    class Meta:
        verbose_name = _("produto")
        verbose_name_plural = _("produtos")
        ordering = ["establishment", "order", "name"]
        indexes = [
            models.Index(fields=["establishment", "is_active", "is_deleted", "is_available"]),
            models.Index(fields=["establishment", "category", "order"]),
            models.Index(fields=["slug"]),
            models.Index(fields=["status", "is_available"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["establishment", "slug"],
                name="unique_product_slug_per_establishment",
                condition=models.Q(is_deleted=False),
            ),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.name}"
    
    @property
    def current_price(self):
        """Retorna preço atual (promocional se válido)."""
        if (self.promotional_price and 
            self.promotional_price_valid_until and 
            self.promotional_price_valid_until > timezone.now()):
            return self.promotional_price
        return self.price
    
    @property
    def has_promotion(self):
        return (self.promotional_price and 
                self.promotional_price_valid_until and 
                self.promotional_price_valid_until > timezone.now())
    
    @property
    def discount_percentage(self):
        """Calcula porcentagem de desconto."""
        if self.has_promotion and self.price > 0:
            discount = ((self.price - self.promotional_price) / self.price) * 100
            return round(discount)
        return 0
    
    def get_addons(self):
        """Retorna adicionais disponíveis para este produto."""
        return self.addons.filter(is_active=True, is_deleted=False).order_by("order")


class ProductImage(TimeStampedUUIDModel, EstablishmentOwnedModel, OrderedModel, ImageModel):
    """
    Imagens do produto.
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name=_("produto"),
    )
    
    class Meta:
        verbose_name = _("imagem do produto")
        verbose_name_plural = _("imagens do produto")
        ordering = ["product", "order"]
    
    def __str__(self):
        return f"{self.product.name} - Imagem {self.order}"


class ProductAddon(TimeStampedUUIDModel, EstablishmentOwnedModel, OrderedModel, PublishableModel):
    """
    Adicionais/Extras do produto (ex: Bacon extra, Borda recheada).
    """
    class SelectionType(models.TextChoices):
        SINGLE = "single", _("Escolher uma opção")
        MULTIPLE = "multiple", _("Escolher múltiplas")
        QUANTITY = "quantity", _("Quantidade livre")
    
    name = models.CharField(_("nome"), max_length=100)
    description = models.TextField(_("descrição"), blank=True)
    selection_type = models.CharField(
        _("tipo de seleção"), max_length=20,
        choices=SelectionType.choices,
        default=SelectionType.SINGLE,
    )
    min_selections = models.PositiveIntegerField(_("mínimo de seleções"), default=0)
    max_selections = models.PositiveIntegerField(_("máximo de seleções"), default=1)
    is_required = models.BooleanField(_("obrigatório"), default=False)
    
    # Produtos aos quais este adicional se aplica
    products = models.ManyToManyField(
        Product,
        related_name="addons",
        blank=True,
        verbose_name=_("produtos"),
    )
    # Ou categorias (aplica a todos produtos da categoria)
    categories = models.ManyToManyField(
        "categories.Category",
        related_name="addons",
        blank=True,
        verbose_name=_("categorias"),
    )
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("adicional do produto")
        verbose_name_plural = _("adicionais do produto")
        ordering = ["establishment", "order", "name"]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.name}"


class ProductAddonOption(TimeStampedUUIDModel, EstablishmentOwnedModel, OrderedModel, ImageModel):
    """
    Opções de um adicional (ex: Para "Borda": Catupiry, Cheddar, Chocolate).
    """
    addon = models.ForeignKey(
        ProductAddon,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name=_("adicional"),
    )
    name = models.CharField(_("nome"), max_length=100)
    description = models.TextField(_("descrição"), blank=True)
    price = models.DecimalField(
        _("preço adicional"), max_digits=10, decimal_places=2, default=0,
    )
    is_default = models.BooleanField(_("padrão"), default=False)
    is_available = models.BooleanField(_("disponível"), default=True)
    
    class Meta:
        verbose_name = _("opção de adicional")
        verbose_name_plural = _("opções de adicional")
        ordering = ["addon", "order", "name"]
    
    def __str__(self):
        return f"{self.addon.name}: {self.name} (+R$ {self.price})"


class ProductAttributeValue(TimeStampedUUIDModel):
    """
    Valores de atributos para um produto específico (para variações).
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="attribute_values",
        verbose_name=_("produto"),
    )
    attribute = models.ForeignKey(
        "categories.ProductAttribute",
        on_delete=models.CASCADE,
        related_name="product_values",
        verbose_name=_("atributo"),
    )
    option = models.ForeignKey(
        "categories.ProductAttributeOption",
        on_delete=models.CASCADE,
        related_name="product_values",
        verbose_name=_("opção"),
    )
    
    class Meta:
        verbose_name = _("valor de atributo do produto")
        verbose_name_plural = _("valores de atributos do produto")
        unique_together = [["product", "attribute"]]
    
    def __str__(self):
        return f"{self.product.name} - {self.attribute.name}: {self.option.name}"


class ProductVariant(TimeStampedUUIDModel, EstablishmentOwnedModel, SlugModel, ImageModel):
    """
    Variações de produto (SKU único para cada combinação de atributos).
    Ex: Hambúrguer Artesanal - P - Mal passado
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
        verbose_name=_("produto base"),
    )
    name = models.CharField(_("nome da variação"), max_length=200, blank=True)
    sku = models.CharField(_("SKU"), max_length=100, unique=True, blank=True)
    price = models.DecimalField(
        _("preço"), max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    promotional_price = models.DecimalField(
        _("preço promocional"), max_digits=10, decimal_places=2, null=True, blank=True,
    )
    stock_quantity = models.PositiveIntegerField(_("estoque"), default=0)
    track_stock = models.BooleanField(_("controlar estoque"), default=False)
    low_stock_threshold = models.PositiveIntegerField(_("alerta estoque baixo"), default=5)
    is_active = models.BooleanField(_("ativo"), default=True)
    
    # Atributos que definem esta variação
    attributes = models.ManyToManyField(
        "categories.ProductAttributeOption",
        related_name="variants",
        verbose_name=_("atributos"),
    )
    
    class Meta:
        verbose_name = _("variação de produto")
        verbose_name_plural = _("variações de produto")
        ordering = ["product", "order", "name"]
    
    def __str__(self):
        return f"{self.product.name} - {self.name or self.sku}"
    
    @property
    def current_price(self):
        if self.promotional_price:
            return self.promotional_price
        return self.price
    
    def is_in_stock(self):
        if not self.track_stock:
            return True
        return self.stock_quantity > 0
    
    def is_low_stock(self):
        if not self.track_stock:
            return False
        return self.stock_quantity <= self.low_stock_threshold


# ==============================================================================
# CARRINHO E PEDIDOS (para WhatsApp)
# ==============================================================================

class Cart(TimeStampedUUIDModel):
    """
    Carrinho de compras temporário (sessão).
    Não salvo no banco - armazenado na sessão do usuário.
    Este modelo é para referência/analytics.
    """
    session_key = models.CharField(_("chave da sessão"), max_length=40, db_index=True)
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.CASCADE,
        related_name="carts",
        verbose_name=_("estabelecimento"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts",
        verbose_name=_("usuário"),
    )
    data = models.JSONField(_("dados do carrinho"), default=dict)
    expires_at = models.DateTimeField(_("expira em"))
    
    class Meta:
        verbose_name = _("carrinho")
        verbose_name_plural = _("carrinhos")
        indexes = [
            models.Index(fields=["session_key", "establishment"]),
            models.Index(fields=["expires_at"]),
        ]
    
    def __str__(self):
        return f"Carrinho {self.session_key} - {self.establishment.name}"


class CartItem(TimeStampedUUIDModel):
    """
    Item do carrinho.
    """
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("carrinho"),
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
        verbose_name=_("produto"),
    )
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cart_items",
        verbose_name=_("variação"),
    )
    quantity = models.PositiveIntegerField(_("quantidade"), default=1)
    unit_price = models.DecimalField(_("preço unitário"), max_digits=10, decimal_places=2)
    addons = models.JSONField(_("adicionais"), default=list)
    notes = models.TextField(_("observações"), blank=True)
    
    class Meta:
        verbose_name = _("item do carrinho")
        verbose_name_plural = _("itens do carrinho")
    
    def __str__(self):
        return f"{self.product.name} x{self.quantity}"
    
    @property
    def total_price(self):
        addons_total = sum(
            Decimal(str(addon.get("price", 0))) * addon.get("quantity", 1)
            for addon in self.addons
        )
        return (self.unit_price + addons_total) * self.quantity


class WhatsAppOrder(TimeStampedUUIDModel):
    """
    Registro de pedidos iniciados via WhatsApp (para analytics).
    Não é um pedido confirmado - apenas registro de intenção.
    """
    class Status(models.TextChoices):
        INITIATED = "initiated", _("Iniciado (clicou no WhatsApp)")
        SENT = "sent", _("Mensagem enviada")
        CONFIRMED = "confirmed", _("Confirmado pelo estabelecimento")
        CANCELLED = "cancelled", _("Cancelado")
    
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.CASCADE,
        related_name="whatsapp_orders",
        verbose_name=_("estabelecimento"),
    )
    session_key = models.CharField(_("chave da sessão"), max_length=40)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="whatsapp_orders",
        verbose_name=_("usuário"),
    )
    status = models.CharField(
        _("status"), max_length=20,
        choices=Status.choices,
        default=Status.INITIATED,
    )
    items = models.JSONField(_("itens"), default=list)
    subtotal = models.DecimalField(_("subtotal"), max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(_("taxa de entrega"), max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(_("total"), max_digits=10, decimal_places=2)
    whatsapp_message = models.TextField(_("mensagem WhatsApp"))
    customer_name = models.CharField(_("nome do cliente"), max_length=255, blank=True)
    customer_phone = models.CharField(_("telefone do cliente"), max_length=20, blank=True)
    customer_notes = models.TextField(_("observações do cliente"), blank=True)
    confirmed_at = models.DateTimeField(_("confirmado em"), null=True, blank=True)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="confirmed_whatsapp_orders",
        verbose_name=_("confirmado por"),
    )
    
    class Meta:
        verbose_name = _("pedido WhatsApp")
        verbose_name_plural = _("pedidos WhatsApp")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["establishment", "status", "created_at"]),
            models.Index(fields=["session_key"]),
        ]
    
    def __str__(self):
        return f"Pedido #{self.pk} - {self.establishment.name} - {self.get_status_display()}"