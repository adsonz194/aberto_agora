"""
Modelos de usuários e autenticação para o Aberto Agora.
"""
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import TimeStampedUUIDModel, SoftDeleteModel
from apps.core.validators import validate_phone_br, validate_cpf, validate_cnpj


class UserManager(BaseUserManager):
    """Manager customizado para o modelo User."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_("O email é obrigatório."))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", UserRole.ADMIN)
        
        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser deve ter is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser deve ter is_superuser=True."))
        
        return self.create_user(email, password, **extra_fields)
    
    def get_by_natural_key(self, email):
        return self.get(email__iexact=email)


class UserRole(models.TextChoices):
    """Papéis de usuário no sistema."""
    ADMIN = "admin", _("Administrador da Plataforma")
    MERCHANT = "merchant", _("Comerciante/Proprietário")
    MANAGER = "manager", _("Gerente de Estabelecimento")
    STAFF = "staff", _("Funcionário/Atendente")
    CUSTOMER = "customer", _("Consumidor")


class User(AbstractUser, TimeStampedUUIDModel, SoftDeleteModel):
    """
    Modelo de usuário customizado.
    Usa email como campo de login principal.
    """
    # Remover username (usamos email)
    username = None
    
    email = models.EmailField(
        _("email"),
        unique=True,
        db_index=True,
    )
    
    role = models.CharField(
        _("papel"),
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CUSTOMER,
        db_index=True,
    )
    
    # Perfil
    full_name = models.CharField(
        _("nome completo"),
        max_length=255,
        blank=True,
    )
    phone = models.CharField(
        _("telefone"),
        max_length=20,
        blank=True,
        validators=[validate_phone_br],
    )
    avatar = models.ImageField(
        _("avatar"),
        upload_to="users/avatars/%Y/%m/",
        blank=True,
        null=True,
    )
    
    # Documentos (para comerciantes)
    cpf = models.CharField(
        _("CPF"),
        max_length=14,
        blank=True,
        validators=[validate_cpf],
        help_text=_("Apenas números ou com formatação"),
    )
    cnpj = models.CharField(
        _("CNPJ"),
        max_length=18,
        blank=True,
        validators=[validate_cnpj],
        help_text=_("Apenas números ou com formatação"),
    )
    
    # Configurações
    language = models.CharField(
        _("idioma"),
        max_length=10,
        choices=settings.LANGUAGES,
        default="pt-br",
    )
    timezone = models.CharField(
        _("fuso horário"),
        max_length=50,
        default="America/Bahia",
    )
    email_notifications = models.BooleanField(
        _("notificações por email"),
        default=True,
    )
    sms_notifications = models.BooleanField(
        _("notificações por SMS"),
        default=False,
    )
    whatsapp_notifications = models.BooleanField(
        _("notificações por WhatsApp"),
        default=False,
    )
    
    # Status
    is_verified = models.BooleanField(
        _("verificado"),
        default=False,
        help_text=_("Email verificado"),
    )
    email_verified_at = models.DateTimeField(
        _("email verificado em"),
        null=True,
        blank=True,
    )
    last_login_ip = models.GenericIPAddressField(
        _("último IP de login"),
        null=True,
        blank=True,
    )
    
    # LGPD
    data_processing_consent = models.BooleanField(
        _("consentimento processamento dados"),
        default=False,
    )
    data_processing_consent_at = models.DateTimeField(
        _("consentimento em"),
        null=True,
        blank=True,
    )
    marketing_consent = models.BooleanField(
        _("consentimento marketing"),
        default=False,
    )
    marketing_consent_at = models.DateTimeField(
        _("marketing consentimento em"),
        null=True,
        blank=True,
    )
    
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    
    objects = UserManager()
    
    class Meta:
        verbose_name = _("usuário")
        verbose_name_plural = _("usuários")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "is_active"]),
            models.Index(fields=["role", "is_active"]),
        ]
    
    def __str__(self):
        return self.email
    
    def get_full_name(self):
        return self.full_name or self.email
    
    def get_short_name(self):
        return self.full_name.split()[0] if self.full_name else self.email.split("@")[0]
    
    @property
    def is_admin(self):
        return self.role == UserRole.ADMIN or self.is_superuser
    
    @property
    def is_merchant(self):
        return self.role in [UserRole.MERCHANT, UserRole.MANAGER]
    
    @property
    def can_access_admin(self):
        return self.is_admin
    
    @property
    def can_access_merchant_panel(self):
        return self.is_merchant or self.is_admin
    
    def get_managed_establishments(self):
        """Retorna estabelecimentos que o usuário gerencia."""
        from apps.establishments.models import EstablishmentUser
        return EstablishmentUser.objects.filter(
            user=self,
            is_active=True,
        ).select_related("establishment")


class UserProfile(TimeStampedUUIDModel):
    """
    Perfil estendido do usuário (dados adicionais).
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name=_("usuário"),
    )
    
    # Endereço
    address_street = models.CharField(_("rua"), max_length=255, blank=True)
    address_number = models.CharField(_("número"), max_length=20, blank=True)
    address_complement = models.CharField(_("complemento"), max_length=100, blank=True)
    address_neighborhood = models.CharField(_("bairro"), max_length=100, blank=True)
    address_city = models.CharField(_("cidade"), max_length=100, blank=True)
    address_state = models.CharField(_("estado"), max_length=2, blank=True)
    address_zipcode = models.CharField(_("CEP"), max_length=9, blank=True)
    
    # Preferências
    preferred_categories = models.ManyToManyField(
        "categories.Category",
        blank=True,
        verbose_name=_("categorias preferidas"),
    )
    favorite_establishments = models.ManyToManyField(
        "establishments.Establishment",
        blank=True,
        verbose_name=_("estabelecimentos favoritos"),
    )
    
    # Dispositivos para push notifications
    fcm_tokens = models.JSONField(
        _("tokens FCM"),
        default=list,
        blank=True,
    )
    
    class Meta:
        verbose_name = _("perfil do usuário")
        verbose_name_plural = _("perfis dos usuários")
    
    def __str__(self):
        return f"Perfil de {self.user.email}"


class UserSession(TimeStampedUUIDModel):
    """
    Rastreamento de sessões de usuário (para segurança).
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sessions_tracked",
        verbose_name=_("usuário"),
    )
    session_key = models.CharField(_("chave da sessão"), max_length=40, db_index=True)
    ip_address = models.GenericIPAddressField(_("IP"))
    user_agent = models.TextField(_("user agent"))
    device_type = models.CharField(_("tipo de dispositivo"), max_length=50, blank=True)
    browser = models.CharField(_("navegador"), max_length=100, blank=True)
    os = models.CharField(_("sistema operacional"), max_length=100, blank=True)
    location = models.CharField(_("localização aproximada"), max_length=255, blank=True)
    is_current = models.BooleanField(_("sessão atual"), default=True)
    expires_at = models.DateTimeField(_("expira em"))
    last_activity = models.DateTimeField(_("última atividade"), auto_now=True)
    
    class Meta:
        verbose_name = _("sessão do usuário")
        verbose_name_plural = _("sessões dos usuários")
        ordering = ["-last_activity"]
        indexes = [
            models.Index(fields=["user", "is_current"]),
            models.Index(fields=["session_key"]),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.ip_address}"


class PasswordResetToken(TimeStampedUUIDModel):
    """
    Tokens de reset de senha (mais seguros que o padrão do Django).
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
        verbose_name=_("usuário"),
    )
    token = models.CharField(_("token"), max_length=64, unique=True, db_index=True)
    used = models.BooleanField(_("usado"), default=False)
    used_at = models.DateTimeField(_("usado em"), null=True, blank=True)
    expires_at = models.DateTimeField(_("expira em"))
    ip_address = models.GenericIPAddressField(_("IP de solicitação"))
    
    class Meta:
        verbose_name = _("token de reset de senha")
        verbose_name_plural = _("tokens de reset de senha")
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"Reset token for {self.user.email}"
    
    @property
    def is_valid(self):
        return not self.used and self.expires_at > timezone.now()
    
    def mark_used(self):
        self.used = True
        self.used_at = timezone.now()
        self.save(update_fields=["used", "used_at"])


class EmailVerificationToken(TimeStampedUUIDModel):
    """
    Tokens de verificação de email.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_verification_tokens",
        verbose_name=_("usuário"),
    )
    token = models.CharField(_("token"), max_length=64, unique=True, db_index=True)
    email = models.EmailField(_("email"))
    used = models.BooleanField(_("usado"), default=False)
    used_at = models.DateTimeField(_("usado em"), null=True, blank=True)
    expires_at = models.DateTimeField(_("expira em"))
    
    class Meta:
        verbose_name = _("token de verificação de email")
        verbose_name_plural = _("tokens de verificação de email")
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"Email verification for {self.email}"
    
    @property
    def is_valid(self):
        return not self.used and self.expires_at > timezone.now()


class LoginAttempt(TimeStampedUUIDModel):
    """
    Registro de tentativas de login (para segurança/auditoria).
    """
    class Status(models.TextChoices):
        SUCCESS = "success", _("Sucesso")
        FAILED = "failed", _("Falha")
        BLOCKED = "blocked", _("Bloqueado")
    
    email = models.EmailField(_("email"), db_index=True)
    ip_address = models.GenericIPAddressField(_("IP"), db_index=True)
    user_agent = models.TextField(_("user agent"))
    status = models.CharField(_("status"), max_length=20, choices=Status.choices)
    failure_reason = models.CharField(_("motivo da falha"), max_length=100, blank=True)
    location = models.CharField(_("localização"), max_length=255, blank=True)
    
    class Meta:
        verbose_name = _("tentativa de login")
        verbose_name_plural = _("tentativas de login")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "created_at"]),
            models.Index(fields=["ip_address", "created_at"]),
        ]
    
    def __str__(self):
        return f"{self.email} - {self.status} - {self.created_at}"