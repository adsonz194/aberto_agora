"""
Modelos de categorias para cardápio.
"""
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import (
    TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel,
    EstablishmentOwnedTimeStampedModel, OrderedModel, PublishableModel,
    SlugModel, ImageModel,
)
from apps.core.managers import ActiveManager, EstablishmentManager


class Category(
    TimeStampedUUIDModel, 
    SoftDeleteModel, 
    EstablishmentOwnedModel, 
    OrderedModel, 
    PublishableModel, 
    SlugModel, 
    ImageModel
):
    """
    Categorias de produtos do cardápio (ex: Hambúrgueres, Pizzas, Bebidas).
    Hierárquicas (podem ter subcategorias).
    """
    name = models.CharField(_("nome"), max_length=100, db_index=True)
    description = models.TextField(_("descrição"), blank=True)
    icon = models.CharField(_("ícone"), max_length=50, blank=True, help_text=_("Nome do ícone (ex: hamburger, pizza)"))
    color = models.CharField(_("cor"), max_length=7, default="#8B0000", help_text=_("Cor hexadecimal para UI"))
    
    # Hierarquia
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        verbose_name=_("categoria pai"),
    )
    
    # Configurações de exibição
    show_in_menu = models.BooleanField(_("mostrar no cardápio"), default=True)
    is_featured = models.BooleanField(_("destaque"), default=False)
    
    # SEO
    meta_title = models.CharField(_("título SEO"), max_length=60, blank=True)
    meta_description = models.TextField(_("descrição SEO"), max_length=160, blank=True)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("categoria")
        verbose_name_plural = _("categorias")
        ordering = ["establishment", "order", "name"]
        indexes = [
            models.Index(fields=["establishment", "is_active", "is_deleted"]),
            models.Index(fields=["establishment", "parent", "order"]),
            models.Index(fields=["slug"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["establishment", "slug"],
                name="unique_category_slug_per_establishment",
                condition=models.Q(is_deleted=False),
            ),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.name}"
    
    @property
    def full_path(self):
        """Retorna caminho completo da categoria (ex: Lanches > Hambúrgueres)."""
        path = [self.name]
        current = self.parent
        while current:
            path.insert(0, current.name)
            current = current.parent
        return " > ".join(path)
    
    def get_descendants(self, include_self=False):
        """Retorna todas as subcategorias descendentes."""
        descendants = []
        if include_self:
            descendants.append(self)
        for child in self.children.filter(is_deleted=False, is_active=True):
            descendants.extend(child.get_descendants(include_self=True))
        return descendants
    
    def get_ancestors(self, include_self=False):
        """Retorna todas as categorias ancestrais."""
        ancestors = []
        current = self.parent
        while current:
            ancestors.insert(0, current)
            current = current.parent
        if include_self:
            ancestors.append(self)
        return ancestors
    
    def get_products_count(self):
        """Conta produtos nesta categoria (incluindo subcategorias)."""
        from apps.products.models import Product
        category_ids = [c.pk for c in self.get_descendants(include_self=True)]
        return Product.objects.active().filter(
            category_id__in=category_ids,
            establishment=self.establishment,
        ).count()


class CategoryEstablishment(TimeStampedUUIDModel):
    """
    Relacionamento muitos-para-muitos entre Categoria (global) e Estabelecimento.
    Para categorias globais da plataforma (EstablishmentCategory).
    """
    category = models.ForeignKey(
        "establishments.EstablishmentCategory",
        on_delete=models.CASCADE,
        related_name="establishment_links",
        verbose_name=_("categoria global"),
    )
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.CASCADE,
        related_name="category_links",
        verbose_name=_("estabelecimento"),
    )
    is_primary = models.BooleanField(_("categoria principal"), default=False)
    display_order = models.PositiveIntegerField(_("ordem"), default=0)
    
    class Meta:
        verbose_name = _("categoria do estabelecimento")
        verbose_name_plural = _("categorias do estabelecimento")
        unique_together = [["category", "establishment"]]
        ordering = ["establishment", "display_order", "category__name"]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.category.name}"


# ==============================================================================
# ATRIBUTOS DE PRODUTO (para variações)
# ==============================================================================

class ProductAttribute(TimeStampedUUIDModel, EstablishmentOwnedModel, OrderedModel):
    """
    Atributos de produto (ex: Tamanho, Ponto da carne, Tipo de massa).
    """
    class InputType(models.TextChoices):
        SELECT = "select", _("Seleção única")
        RADIO = "radio", _("Radio buttons")
        CHECKBOX = "checkbox", _("Múltipla escolha")
        COLOR = "color", _("Seletor de cor")
    
    name = models.CharField(_("nome"), max_length=100)
    slug = models.SlugField(_("slug"), max_length=120, allow_unicode=True)
    description = models.TextField(_("descrição"), blank=True)
    input_type = models.CharField(
        _("tipo de entrada"), max_length=20,
        choices=InputType.choices,
        default=InputType.SELECT,
    )
    is_required = models.BooleanField(_("obrigatório"), default=False)
    is_variant = models.BooleanField(
        _("gera variação de SKU"), default=False,
        help_text=_("Se verdadeiro, cada combinação cria uma variação de produto"),
    )
    
    class Meta:
        verbose_name = _("atributo de produto")
        verbose_name_plural = _("atributos de produto")
        ordering = ["establishment", "order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["establishment", "slug"],
                name="unique_attribute_slug_per_establishment",
            ),
        ]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.name}"


class ProductAttributeOption(TimeStampedUUIDModel, OrderedModel):
    """
    Opções de um atributo (ex: P, M, G para Tamanho).
    """
    attribute = models.ForeignKey(
        ProductAttribute,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name=_("atributo"),
    )
    name = models.CharField(_("nome"), max_length=100)
    slug = models.SlugField(_("slug"), max_length=120, allow_unicode=True)
    color = models.CharField(_("cor"), max_length=7, blank=True, help_text=_("Cor hexadecimal"))
    price_adjustment = models.DecimalField(
        _("ajuste de preço"), max_digits=10, decimal_places=2, default=0,
        help_text=_("Valor adicionado/subtraído do preço base"),
    )
    is_default = models.BooleanField(_("padrão"), default=False)
    
    class Meta:
        verbose_name = _("opção de atributo")
        verbose_name_plural = _("opções de atributo")
        ordering = ["attribute", "order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["attribute", "slug"],
                name="unique_option_slug_per_attribute",
            ),
        ]
    
    def __str__(self):
        return f"{self.attribute.name}: {self.name}"