"""
Modelos de estabelecimentos, cidades, localidades e horários.
"""
import uuid
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.core.models import (
    TimeStampedUUIDModel, SoftDeleteModel, EstablishmentOwnedModel,
    EstablishmentOwnedTimeStampedModel, OrderedModel, PublishableModel,
    SlugModel, MetaTagsModel, ImageModel,
)
from apps.core.validators import validate_phone_br, validate_cnpj, validate_cep
from apps.core.managers import ActiveManager, PublishedManager, EstablishmentManager


class City(TimeStampedUUIDModel, SoftDeleteModel, PublishableModel):
    """
    Cidades atendidas pela plataforma.
    """
    name = models.CharField(_("nome"), max_length=100, db_index=True)
    slug = models.SlugField(_("slug"), max_length=120, unique=True, allow_unicode=True)
    state = models.CharField(_("estado"), max_length=2, db_index=True)
    state_name = models.CharField(_("nome do estado"), max_length=50)
    ibge_code = models.CharField(_("código IBGE"), max_length=7, unique=True, blank=True)
    
    # Coordenadas para mapa
    latitude = models.DecimalField(
        _("latitude"), max_digits=10, decimal_places=8, null=True, blank=True
    )
    longitude = models.DecimalField(
        _("longitude"), max_digits=11, decimal_places=8, null=True, blank=True
    )
    
    # Configurações
    is_main_city = models.BooleanField(_("cidade principal"), default=False)
    display_order = models.PositiveIntegerField(_("ordem de exibição"), default=0)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("cidade")
        verbose_name_plural = _("cidades")
        ordering = ["display_order", "name"]
        indexes = [
            models.Index(fields=["state", "is_active"]),
            models.Index(fields=["slug"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "state"],
                name="unique_city_state",
                condition=models.Q(is_deleted=False),
            ),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.state}"


class Locality(TimeStampedUUIDModel, SoftDeleteModel, PublishableModel):
    """
    Localidades/bairros dentro de uma cidade.
    """
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name="localities",
        verbose_name=_("cidade"),
    )
    name = models.CharField(_("nome"), max_length=100, db_index=True)
    slug = models.SlugField(_("slug"), max_length=120, allow_unicode=True)
    
    # Coordenadas
    latitude = models.DecimalField(
        _("latitude"), max_digits=10, decimal_places=8, null=True, blank=True
    )
    longitude = models.DecimalField(
        _("longitude"), max_digits=11, decimal_places=8, null=True, blank=True
    )
    
    display_order = models.PositiveIntegerField(_("ordem de exibição"), default=0)
    
    objects = ActiveManager()
    all_objects = models.Manager()
    
    class Meta:
        verbose_name = _("localidade")
        verbose_name_plural = _("localidades")
        ordering = ["city", "display_order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["city", "slug"],
                name="unique_locality_slug_per_city",
                condition=models.Q(is_deleted=False),
            ),
        ]
    
    def __str__(self):
        return f"{self.name}, {self.city.name}"


class EstablishmentCategory(TimeStampedUUIDModel):
    """
    Categorias principais de estabelecimento (Hamburgueria, Pizzaria, etc.).
    Diferente de MenuCategory que é para cardápio.
    """
    name = models.CharField(_("nome"), max_length=100, unique=True)
    slug = models.SlugField(_("slug"), max_length=120, unique=True, allow_unicode=True)
    description = models.TextField(_("descrição"), blank=True)
    icon = models.CharField(_("ícone"), max_length=50, blank=True, help_text=_("Nome do ícone (ex: hamburger, pizza)"))
    color = models.CharField(_("cor"), max_length=7, default="#8B0000", help_text=_("Cor hexadecimal"))
    
    display_order = models.PositiveIntegerField(_("ordem"), default=0)
    is_active = models.BooleanField(_("ativo"), default=True, db_index=True)
    
    class Meta:
        verbose_name = _("categoria de estabelecimento")
        verbose_name_plural = _("categorias de estabelecimento")
        ordering = ["display_order", "name"]
    
    def __str__(self):
        return self.name


class Establishment(
    TimeStampedUUIDModel, 
    SoftDeleteModel, 
    PublishableModel, 
    SlugModel, 
    MetaTagsModel, 
    ImageModel
):
    """
    Modelo principal de estabelecimento.
    """
    class Status(models.TextChoices):
        DRAFT = "draft", _("Rascunho")
        PENDING = "pending", _("Pendente de Aprovação")
        ACTIVE = "active", _("Ativo")
        SUSPENDED = "suspended", _("Suspenso")
        REJECTED = "rejected", _("Rejeitado")
        CLOSED = "closed", _("Encerrado")
    
    # Dono/Responsável
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_establishments",
        verbose_name=_("proprietário"),
    )
    
    # Identificação
    name = models.CharField(_("nome"), max_length=200, db_index=True)
    trade_name = models.CharField(_("nome fantasia"), max_length=200, blank=True)
    description = models.TextField(_("descrição"), blank=True)
    
    # Documentos
    cnpj = models.CharField(
        _("CNPJ"), max_length=18, unique=True, blank=True,
        validators=[validate_cnpj],
    )
    state_registration = models.CharField(
        _("inscrição estadual"), max_length=20, blank=True,
    )
    municipal_registration = models.CharField(
        _("inscrição municipal"), max_length=20, blank=True,
    )
    
    # Contato
    phone = models.CharField(
        _("telefone"), max_length=20, blank=True,
        validators=[validate_phone_br],
    )
    whatsapp = models.CharField(
        _("WhatsApp"), max_length=20, blank=True,
        validators=[validate_phone_br],
        help_text=_("Número para pedidos via WhatsApp"),
    )
    email = models.EmailField(_("email"), blank=True)
    website = models.URLField(_("site"), blank=True)
    instagram = models.CharField(_("Instagram"), max_length=100, blank=True)
    facebook = models.CharField(_("Facebook"), max_length=100, blank=True)
    
    # Endereço
    address_street = models.CharField(_("rua"), max_length=255)
    address_number = models.CharField(_("número"), max_length=20)
    address_complement = models.CharField(_("complemento"), max_length=100, blank=True)
    address_neighborhood = models.CharField(_("bairro"), max_length=100)
    address_zipcode = models.CharField(
        _("CEP"), max_length=9,
        validators=[validate_cep],
    )
    address_city = models.ForeignKey(
        City,
        on_delete=models.PROTECT,
        related_name="establishments",
        verbose_name=_("cidade"),
    )
    address_locality = models.ForeignKey(
        Locality,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="establishments",
        verbose_name=_("localidade"),
    )
    
    # Coordenadas
    latitude = models.DecimalField(
        _("latitude"), max_digits=10, decimal_places=8, null=True, blank=True
    )
    longitude = models.DecimalField(
        _("longitude"), max_digits=11, decimal_places=8, null=True, blank=True
    )
    
    # Categorias
    categories = models.ManyToManyField(
        EstablishmentCategory,
        related_name="establishments",
        verbose_name=_("categorias"),
        blank=True,
    )
    primary_category = models.ForeignKey(
        EstablishmentCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="primary_establishments",
        verbose_name=_("categoria principal"),
    )
    
    # Status e configurações
    status = models.CharField(
        _("status"), max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    is_active = models.BooleanField(_("ativo"), default=True, db_index=True)
    is_publicly_visible = models.BooleanField(
        _("visível publicamente"), default=False, db_index=True,
        help_text=_("Aparece no marketplace (requer assinatura ativa)"),
    )
    accepting_orders = models.BooleanField(
        _("aceitando pedidos"), default=False,
        help_text=_("Diferente de 'aberto' - controla se aceita pedidos no WhatsApp"),
    )
    
    # Temporariamente fechado
    temporarily_closed = models.BooleanField(_("temporariamente fechado"), default=False)
    temporary_closure_reason = models.CharField(_("motivo fechamento temporário"), max_length=255, blank=True)
    temporary_closure_until = models.DateTimeField(_("fechado até"), null=True, blank=True)
    
    # Destaques
    is_featured = models.BooleanField(_("destaque"), default=False)
    is_sponsored = models.BooleanField(_("patrocinado"), default=False)
    sponsored_until = models.DateTimeField(_("patrocinado até"), null=True, blank=True)
    
    # Configurações de pedido
    min_order_value = models.DecimalField(
        _("valor mínimo do pedido"), max_digits=10, decimal_places=2, default=0,
    )
    delivery_fee = models.DecimalField(
        _("taxa de entrega"), max_digits=10, decimal_places=2, default=0,
    )
    delivery_time_min = models.PositiveIntegerField(_("tempo mínimo de entrega (min)"), default=30)
    delivery_time_max = models.PositiveIntegerField(_("tempo máximo de entrega (min)"), default=60)
    
    # Avaliações (para futuro)
    rating = models.DecimalField(_("avaliação"), max_digits=3, decimal_places=2, default=0)
    reviews_count = models.PositiveIntegerField(_("quantidade de avaliações"), default=0)
    
    # Estatísticas (cache)
    views_count = models.PositiveIntegerField(_("visualizações"), default=0)
    whatsapp_clicks_count = models.PositiveIntegerField(_("cliques no WhatsApp"), default=0)
    
    # LGPD
    data_processing_consent = models.BooleanField(_("consentimento LGPD"), default=False)
    data_processing_consent_at = models.DateTimeField(_("consentimento em"), null=True, blank=True)
    
    # Managers
    objects = ActiveManager()
    all_objects = models.Manager()
    published = PublishedManager()
    
    class Meta:
        verbose_name = _("estabelecimento")
        verbose_name_plural = _("estabelecimentos")
        ordering = ["-is_featured", "-is_sponsored", "-created_at"]
        indexes = [
            models.Index(fields=["status", "is_active", "is_publicly_visible"]),
            models.Index(fields=["address_city", "is_publicly_visible"]),
            models.Index(fields=["slug"]),
            models.Index(fields=["cnpj"]),
        ]
    
    def __str__(self):
        return self.trade_name or self.name
    
    def save(self, *args, **kwargs):
        # Auto-generate slug from name
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.name, allow_unicode=True)
            self.slug = base_slug
            counter = 1
            while Establishment.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{counter}"
                counter += 1
        
        super().save(*args, **kwargs)
    
    @property
    def display_name(self):
        return self.trade_name or self.name
    
    @property
    def full_address(self):
        parts = [
            self.address_street,
            self.address_number,
            self.address_complement,
            self.address_neighborhood,
            self.address_city.name,
            self.address_city.state,
        ]
        return ", ".join(filter(None, parts))
    
    @property
    def current_subscription(self):
        """Retorna assinatura ativa atual."""
        from apps.subscriptions.models import Subscription
        return self.subscriptions.filter(
            status=Subscription.Status.ACTIVE,
        ).first()
    
    @property
    def has_active_subscription(self):
        sub = self.current_subscription
        return sub and sub.is_active
    
    def is_open_now(self):
        """
        Verifica se o estabelecimento está aberto agora.
        Considera horários de funcionamento, fechamento temporário e exceções.
        """
        if not self.is_active or self.status != self.Status.ACTIVE:
            return False
        
        if self.temporarily_closed:
            if self.temporary_closure_until and self.temporary_closure_until > timezone.now():
                return False
            elif not self.temporary_closure_until:
                return False
        
        now = timezone.localtime(timezone.now())
        current_weekday = now.weekday()  # 0=Segunda, 6=Domingo
        current_time = now.time()
        
        # Verificar exceções (feriados, etc.)
        exception = self.hours_exceptions.filter(
            date=now.date(),
        ).first()
        
        if exception:
            if exception.is_closed:
                return False
            if exception.opens_at and exception.closes_at:
                return exception.opens_at <= current_time < exception.closes_at
        
        # Verificar horários normais
        hours = self.business_hours.filter(
            weekday=current_weekday,
            is_active=True,
        ).first()
        
        if not hours or hours.is_closed:
            return False
        
        # Verificar se horário atravessa meia-noite
        if hours.opens_at <= hours.closes_at:
            # Horário normal (ex: 08:00 - 22:00)
            return hours.opens_at <= current_time < hours.closes_at
        else:
            # Atravessa meia-noite (ex: 18:00 - 02:00)
            return current_time >= hours.opens_at or current_time < hours.closes_at
    
    def get_current_status_display(self):
        """Retorna status atual para exibição."""
        if not self.is_active or self.status != self.Status.ACTIVE:
            return "Fechado"
        
        if self.temporarily_closed:
            if self.temporary_closure_until:
                return f"Fechado temporariamente até {self.temporary_closure_until.strftime('%d/%m/%Y')}"
            return "Fechado temporariamente"
        
        if self.is_open_now():
            if self.accepting_orders:
                return "Aberto - Aceitando pedidos"
            return "Aberto"
        
        return "Fechado"
    
    def get_next_opening_time(self):
        """Retorna próximo horário de abertura."""
        now = timezone.localtime(timezone.now())
        
        # Próximos 7 dias
        for i in range(7):
            check_date = now + timezone.timedelta(days=i)
            weekday = check_date.weekday()
            
            # Verificar exceção
            exception = self.hours_exceptions.filter(date=check_date.date()).first()
            if exception:
                if exception.is_closed:
                    continue
                if exception.opens_at:
                    return check_date.replace(
                        hour=exception.opens_at.hour,
                        minute=exception.opens_at.minute,
                        second=0,
                        microsecond=0,
                    )
            
            # Horário normal
            hours = self.business_hours.filter(
                weekday=weekday, is_active=True
            ).first()
            
            if hours and not hours.is_closed:
                if i == 0 and hours.opens_at <= now.time() < hours.closes_at:
                    # Já está aberto hoje
                    return None
                return check_date.replace(
                    hour=hours.opens_at.hour,
                    minute=hours.opens_at.minute,
                    second=0,
                    microsecond=0,
                )
        
        return None
    
    def get_whatsapp_url(self, message=None):
        """
        Gera URL do WhatsApp com mensagem pré-preenchida.
        """
        import urllib.parse
        
        # Usar WhatsApp específico ou telefone geral
        phone = self.whatsapp or self.phone
        if not phone:
            return None
        
        # Limpar número (apenas dígitos)
        clean_phone = ''.join(filter(str.isdigit, phone))
        
        # Garantir código do país (Brasil = 55)
        if not clean_phone.startswith('55'):
            clean_phone = '55' + clean_phone
        
        base_url = f"https://wa.me/{clean_phone}"
        
        if message:
            encoded_message = urllib.parse.quote(message)
            base_url += f"?text={encoded_message}"
        
        return base_url


class EstablishmentUser(TimeStampedUUIDModel):
    """
    Relacionamento usuário-estabelecimento (multi-tenancy).
    Um usuário pode gerenciar múltiplos estabelecimentos.
    """
    class Role(models.TextChoices):
        OWNER = "owner", _("Proprietário")
        MANAGER = "manager", _("Gerente")
        STAFF = "staff", _("Atendente")
        VIEWER = "viewer", _("Visualizador")
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="establishment_users",
        verbose_name=_("usuário"),
    )
    establishment = models.ForeignKey(
        Establishment,
        on_delete=models.CASCADE,
        related_name="establishment_users",
        verbose_name=_("estabelecimento"),
    )
    role = models.CharField(
        _("papel"), max_length=20,
        choices=Role.choices,
        default=Role.STAFF,
    )
    is_active = models.BooleanField(_("ativo"), default=True, db_index=True)
    
    # Permissões granulares
    can_manage_menu = models.BooleanField(_("gerenciar cardápio"), default=True)
    can_manage_orders = models.BooleanField(_("gerenciar pedidos"), default=True)
    can_manage_hours = models.BooleanField(_("gerenciar horários"), default=True)
    can_manage_promotions = models.BooleanField(_("gerenciar promoções"), default=True)
    can_view_analytics = models.BooleanField(_("ver estatísticas"), default=True)
    can_manage_settings = models.BooleanField(_("gerenciar configurações"), default=False)
    can_manage_users = models.BooleanField(_("gerenciar usuários"), default=False)
    can_manage_subscription = models.BooleanField(_("gerenciar assinatura"), default=False)
    
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invited_establishment_users",
        verbose_name=_("convidado por"),
    )
    invited_at = models.DateTimeField(_("convidado em"), auto_now_add=True)
    accepted_at = models.DateTimeField(_("aceito em"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("usuário do estabelecimento")
        verbose_name_plural = _("usuários do estabelecimento")
        unique_together = [["user", "establishment"]]
        indexes = [
            models.Index(fields=["user", "is_active"]),
            models.Index(fields=["establishment", "is_active"]),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.establishment.name} ({self.get_role_display()})"
    
    def accept_invitation(self):
        self.accepted_at = timezone.now()
        self.is_active = True
        self.save(update_fields=["accepted_at", "is_active"])


class BusinessHours(TimeStampedUUIDModel, EstablishmentOwnedModel, OrderedModel):
    """
    Horários de funcionamento por dia da semana.
    """
    class Weekday(models.IntegerChoices):
        MONDAY = 0, _("Segunda-feira")
        TUESDAY = 1, _("Terça-feira")
        WEDNESDAY = 2, _("Quarta-feira")
        THURSDAY = 3, _("Quinta-feira")
        FRIDAY = 4, _("Sexta-feira")
        SATURDAY = 5, _("Sábado")
        SUNDAY = 6, _("Domingo")
    
    weekday = models.IntegerField(
        _("dia da semana"),
        choices=Weekday.choices,
        db_index=True,
    )
    opens_at = models.TimeField(_("abre às"), null=True, blank=True)
    closes_at = models.TimeField(_("fecha às"), null=True, blank=True)
    is_closed = models.BooleanField(_("fechado neste dia"), default=False)
    is_active = models.BooleanField(_("ativo"), default=True)
    
    # Para horários divididos (ex: almoço e jantar)
    # Segunda janela opcional
    opens_at_2 = models.TimeField(_("abre às (2ª janela)"), null=True, blank=True)
    closes_at_2 = models.TimeField(_("fecha às (2ª janela)"), null=True, blank=True)
    
    class Meta:
        verbose_name = _("horário de funcionamento")
        verbose_name_plural = _("horários de funcionamento")
        unique_together = [["establishment", "weekday"]]
        ordering = ["weekday"]
    
    def __str__(self):
        if self.is_closed:
            return f"{self.get_weekday_display()}: Fechado"
        if not self.opens_at or not self.closes_at:
            return f"{self.get_weekday_display()}: Não informado"
        
        result = f"{self.get_weekday_display()}: {self.opens_at.strftime('%H:%M')} - {self.closes_at.strftime('%H:%M')}"
        if self.opens_at_2 and self.closes_at_2:
            result += f" / {self.opens_at_2.strftime('%H:%M')} - {self.closes_at_2.strftime('%H:%M')}"
        return result
    
    def is_open_at(self, check_time):
        """Verifica se está aberto em um horário específico."""
        if self.is_closed or not self.opens_at or not self.closes_at:
            return False
        
        # Primeira janela
        if self.opens_at <= self.closes_at:
            in_first = self.opens_at <= check_time < self.closes_at
        else:
            # Atravessa meia-noite
            in_first = check_time >= self.opens_at or check_time < self.closes_at
        
        if in_first:
            return True
        
        # Segunda janela
        if self.opens_at_2 and self.closes_at_2:
            if self.opens_at_2 <= self.closes_at_2:
                return self.opens_at_2 <= check_time < self.closes_at_2
            else:
                return check_time >= self.opens_at_2 or check_time < self.closes_at_2
        
        return False


class BusinessHoursException(TimeStampedUUIDModel, EstablishmentOwnedModel):
    """
    Exceções de horário (feriados, eventos especiais).
    """
    date = models.DateField(_("data"), db_index=True)
    name = models.CharField(_("nome/evento"), max_length=100)
    is_closed = models.BooleanField(_("fechado todo o dia"), default=False)
    opens_at = models.TimeField(_("abre às"), null=True, blank=True)
    closes_at = models.TimeField(_("fecha às"), null=True, blank=True)
    description = models.TextField(_("descrição"), blank=True)
    is_recurring = models.BooleanField(_("recorrente anual"), default=False)
    
    class Meta:
        verbose_name = _("exceção de horário")
        verbose_name_plural = _("exceções de horário")
        unique_together = [["establishment", "date"]]
        ordering = ["date"]
    
    def __str__(self):
        status = "Fechado" if self.is_closed else f"{self.opens_at} - {self.closes_at}"
        return f"{self.date.strftime('%d/%m/%Y')} - {self.name}: {status}"


class EstablishmentImage(TimeStampedUUIDModel, EstablishmentOwnedModel, OrderedModel, ImageModel):
    """
    Imagens do estabelecimento (galeria).
    """
    class ImageType(models.TextChoices):
        LOGO = "logo", _("Logo")
        COVER = "cover", _("Capa/Banner")
        GALLERY = "gallery", _("Galeria")
        AMBIENCE = "ambience", _("Ambiente")
        EXTERIOR = "exterior", _("Fachada")
    
    image_type = models.CharField(
        _("tipo"), max_length=20,
        choices=ImageType.choices,
        default=ImageType.GALLERY,
    )
    title = models.CharField(_("título"), max_length=100, blank=True)
    
    class Meta:
        verbose_name = _("imagem do estabelecimento")
        verbose_name_plural = _("imagens do estabelecimento")
        ordering = ["image_type", "order"]
    
    def __str__(self):
        return f"{self.establishment.name} - {self.get_image_type_display()}"


class EstablishmentSettings(TimeStampedUUIDModel):
    """
    Configurações avançadas do estabelecimento (OneToOne).
    """
    establishment = models.OneToOneField(
        Establishment,
        on_delete=models.CASCADE,
        related_name="settings",
        verbose_name=_("estabelecimento"),
    )
    
    # Notificações
    notify_new_order_email = models.BooleanField(_("notificar novo pedido (email)"), default=True)
    notify_new_order_whatsapp = models.BooleanField(_("notificar novo pedido (WhatsApp)"), default=False)
    notify_new_order_push = models.BooleanField(_("notificar novo pedido (push)"), default=True)
    
    # Pedidos
    auto_accept_orders = models.BooleanField(_("aceitar pedidos automaticamente"), default=False)
    order_confirmation_message = models.TextField(
        _("mensagem de confirmação de pedido"),
        blank=True,
        help_text=_("Mensagem enviada ao cliente após pedido no WhatsApp"),
    )
    
    # Integrações
    pos_integration = models.CharField(_("integração PDV"), max_length=50, blank=True)
    pos_config = models.JSONField(_("configuração PDV"), default=dict, blank=True)
    
    # SEO
    custom_meta_tags = models.JSONField(_("meta tags customizadas"), default=dict, blank=True)
    
    # API
    api_key = models.CharField(_("chave de API"), max_length=64, blank=True)
    webhook_url = models.URLField(_("URL de webhook"), blank=True)
    webhook_events = models.JSONField(_("eventos de webhook"), default=list, blank=True)
    
    class Meta:
        verbose_name = _("configurações do estabelecimento")
        verbose_name_plural = _("configurações dos estabelecimentos")
    
    def __str__(self):
        return f"Configurações de {self.establishment.name}"