"""
Modelos base e abstratos para o projeto Aberto Agora.
"""
import uuid
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """
    Modelo abstrato que adiciona campos de created_at e updated_at.
    """
    created_at = models.DateTimeField(
        _("criado em"),
        auto_now_add=True,
        db_index=True,
    )
    updated_at = models.DateTimeField(
        _("atualizado em"),
        auto_now=True,
    )
    
    class Meta:
        abstract = True
        ordering = ["-created_at"]


class UUIDModel(models.Model):
    """
    Modelo abstrato que usa UUID como chave primária.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("ID"),
    )
    
    class Meta:
        abstract = True


class TimeStampedUUIDModel(TimeStampedModel, UUIDModel):
    """
    Modelo abstrato combinando UUID + timestamps.
    """
    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    """
    Modelo abstrato para soft delete.
    Registros não são realmente excluídos, apenas marcados como deletados.
    """
    deleted_at = models.DateTimeField(
        _("excluído em"),
        null=True,
        blank=True,
        db_index=True,
    )
    is_deleted = models.BooleanField(
        _("excluído"),
        default=False,
        db_index=True,
    )
    
    class Meta:
        abstract = True
    
    def delete(self, using=None, keep_parents=False):
        """Soft delete - marca como excluído ao invés de remover."""
        self.deleted_at = timezone.now()
        self.is_deleted = True
        self.save(update_fields=["deleted_at", "is_deleted"])
    
    def hard_delete(self):
        """Exclusão permanente - usar com cautela."""
        super().delete()
    
    def restore(self):
        """Restaura um registro soft-deleted."""
        self.deleted_at = None
        self.is_deleted = False
        self.save(update_fields=["deleted_at", "is_deleted"])


class ActiveManager(models.Manager):
    """
    Manager que retorna apenas objetos não deletados (soft delete).
    """
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
    
    def all_with_deleted(self):
        return super().get_queryset()
    
    def deleted_only(self):
        return super().get_queryset().filter(is_deleted=True)


class EstablishmentOwnedModel(models.Model):
    """
    Modelo abstrato para dados que pertencem a um estabelecimento.
    Garante isolamento de dados por estabelecimento.
    """
    establishment = models.ForeignKey(
        "establishments.Establishment",
        on_delete=models.CASCADE,
        verbose_name=_("estabelecimento"),
        related_name="%(class)s_set",
    )
    
    class Meta:
        abstract = True
    
    def save(self, *args, **kwargs):
        # Validação de isolamento pode ser adicionada aqui
        super().save(*args, **kwargs)


class EstablishmentOwnedTimeStampedModel(EstablishmentOwnedModel, TimeStampedModel):
    """
    Modelo abstrato para dados de estabelecimento com timestamps.
    """
    class Meta:
        abstract = True
        ordering = ["-created_at"]


class EstablishmentOwnedUUIDModel(EstablishmentOwnedModel, UUIDModel):
    """
    Modelo abstrato para dados de estabelecimento com UUID.
    """
    class Meta:
        abstract = True


class OrderedModel(models.Model):
    """
    Modelo abstrato para ordenação manual (drag-and-drop).
    """
    order = models.PositiveIntegerField(
        _("ordem"),
        default=0,
        db_index=True,
        help_text=_("Ordem de exibição (menor = primeiro)"),
    )
    
    class Meta:
        abstract = True
        ordering = ["order"]


class EstablishmentOwnedOrderedModel(EstablishmentOwnedModel, OrderedModel):
    """
    Modelo abstrato para itens ordenados pertencentes a estabelecimento.
    """
    class Meta:
        abstract = True
        ordering = ["order"]


class SlugModel(models.Model):
    """
    Modelo abstrato com campo slug único.
    """
    slug = models.SlugField(
        _("slug"),
        max_length=255,
        unique=True,
        allow_unicode=True,
        help_text=_("Identificador único para URLs amigáveis"),
    )
    
    class Meta:
        abstract = True


class EstablishmentOwnedSlugModel(EstablishmentOwnedModel, SlugModel):
    """
    Modelo abstrato com slug único por estabelecimento.
    """
    class Meta:
        abstract = True
        constraints = [
            models.UniqueConstraint(
                fields=["establishment", "slug"],
                name="%(class)s_unique_slug_per_establishment",
            ),
        ]


class MetaTagsModel(models.Model):
    """
    Modelo abstrato para SEO meta tags.
    """
    meta_title = models.CharField(
        _("título SEO"),
        max_length=60,
        blank=True,
        help_text=_("Título para motores de busca (máx. 60 chars)"),
    )
    meta_description = models.TextField(
        _("descrição SEO"),
        max_length=160,
        blank=True,
        help_text=_("Descrição para motores de busca (máx. 160 chars)"),
    )
    meta_keywords = models.CharField(
        _("palavras-chave SEO"),
        max_length=255,
        blank=True,
        help_text=_("Palavras-chave separadas por vírgula"),
    )
    meta_robots = models.CharField(
        _("robots SEO"),
        max_length=50,
        blank=True,
        default="index, follow",
        help_text=_("Diretivas para robôs de busca"),
    )
    
    class Meta:
        abstract = True


class ImageModel(models.Model):
    """
    Modelo abstrato para campos de imagem com Cloudinary.
    """
    image = models.ImageField(
        _("imagem"),
        upload_to="core/%Y/%m/",
        blank=True,
        null=True,
    )
    image_alt = models.CharField(
        _("texto alternativo"),
        max_length=255,
        blank=True,
        help_text=_("Descrição da imagem para acessibilidade"),
    )
    image_caption = models.CharField(
        _("legenda"),
        max_length=255,
        blank=True,
    )
    
    class Meta:
        abstract = True


class PublishableModel(models.Model):
    """
    Modelo abstrato para conteúdo publicável (rascunho/publicado).
    """
    class PublishStatus(models.TextChoices):
        DRAFT = "draft", _("Rascunho")
        PUBLISHED = "published", _("Publicado")
        ARCHIVED = "archived", _("Arquivado")
    
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=PublishStatus.choices,
        default=PublishStatus.DRAFT,
        db_index=True,
    )
    published_at = models.DateTimeField(
        _("publicado em"),
        null=True,
        blank=True,
        db_index=True,
    )
    
    class Meta:
        abstract = True
    
    def publish(self):
        self.status = self.PublishStatus.PUBLISHED
        self.published_at = timezone.now()
        self.save(update_fields=["status", "published_at"])
    
    def unpublish(self):
        self.status = self.PublishStatus.DRAFT
        self.published_at = None
        self.save(update_fields=["status", "published_at"])
    
    def archive(self):
        self.status = self.PublishStatus.ARCHIVED
        self.save(update_fields=["status"])
    
    @property
    def is_published(self):
        return self.status == self.PublishStatus.PUBLISHED


class EstablishmentOwnedPublishableModel(EstablishmentOwnedModel, PublishableModel):
    """
    Modelo abstrato para conteúdo publicável de estabelecimento.
    """
    class Meta:
        abstract = True