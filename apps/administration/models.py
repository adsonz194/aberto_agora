"""
Modelos para configurações da administração da plataforma.
"""
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings

from apps.core.models import TimeStampedUUIDModel, SoftDeleteModel


class PlatformSettings(TimeStampedUUIDModel):
    """
    Configurações globais da plataforma (singleton).
    """
    # Identificação
    platform_name = models.CharField(_("nome da plataforma"), max_length=100, default="Aberto Agora")
    platform_tagline = models.CharField(_("slogan"), max_length=200, default="Encontre o que está aberto agora")
    platform_description = models.TextField(_("descrição"), blank=True)
    
    # Contato
    support_email = models.EmailField(_("email de suporte"), default="suporte@abertoagora.com.br")
    support_phone = models.CharField(_("telefone de suporte"), max_length=20, blank=True)
    support_whatsapp = models.CharField(_("WhatsApp de suporte"), max_length=20, blank=True)
    admin_email = models.EmailField(_("email do administrador"), default="admin@abertoagora.com.br")
    
    # URLs
    privacy_policy_url = models.URLField(_("URL política de privacidade"), default="https://abertoagora.com.br/privacidade")
    terms_of_service_url = models.URLField(_("URL termos de uso"), default="https://abertoagora.com.br/termos")
    frontend_url = models.URLField(_("URL do frontend"), default="https://abertoagora.com.br")
    
    # Feature flags
    enable_free_trial = models.BooleanField(_("habilitar teste grátis"), default=True)
    free_trial_days = models.PositiveIntegerField(_("dias de teste grátis"), default=7)
    enable_payment_integration = models.BooleanField(_("habilitar integração de pagamento"), default=False)
    enable_whatsapp_api = models.BooleanField(_("habilitar WhatsApp API"), default=False)
    enable_analytics = models.BooleanField(_("habilitar analytics"), default=True)
    maintenance_mode = models.BooleanField(_("modo manutenção"), default=False)
    maintenance_message = models.TextField(_("mensagem de manutenção"), blank=True)
    
    # Configurações de assinatura
    default_trial_days = models.PositiveIntegerField(_("dias de teste padrão"), default=7)
    max_failed_payments_before_suspend = models.PositiveIntegerField(_("máx. falhas antes de suspender"), default=3)
    grace_period_days = models.PositiveIntegerField(_("período de carência (dias)"), default=3)
    
    # Configurações de publicidade
    min_ad_campaign_budget = models.DecimalField(_("orçamento mínimo campanha"), max_digits=10, decimal_places=2, default=20)
    ad_commission_percentage = models.DecimalField(_("comissão da plataforma (%)"), max_digits=5, decimal_places=2, default=0)
    
    # Limites
    max_file_size_mb = models.PositiveIntegerField(_("tamanho máximo arquivo (MB)"), default=10)
    allowed_image_types = models.JSONField(_("tipos de imagem permitidos"), default=list, blank=True)
    
    # SEO
    default_meta_title = models.CharField(_("título SEO padrão"), max_length=60, blank=True)
    default_meta_description = models.TextField(_("descrição SEO padrão"), max_length=160, blank=True)
    google_analytics_id = models.CharField(_("Google Analytics ID"), max_length=50, blank=True)
    google_tag_manager_id = models.CharField(_("Google Tag Manager ID"), max_length=50, blank=True)
    facebook_pixel_id = models.CharField(_("Facebook Pixel ID"), max_length=50, blank=True)
    
    # Redes sociais
    instagram_url = models.URLField(_("Instagram"), blank=True)
    facebook_url = models.URLField(_("Facebook"), blank=True)
    linkedin_url = models.URLField(_("LinkedIn"), blank=True)
    youtube_url = models.URLField(_("YouTube"), blank=True)
    
    class Meta:
        verbose_name = _("configuração da plataforma")
        verbose_name_plural = _("configurações da plataforma")
    
    def __str__(self):
        return "Configurações da Plataforma"
    
    def save(self, *args, **kwargs):
        # Garantir singleton
        if not self.pk and PlatformSettings.objects.exists():
            raise ValueError("Já existe uma configuração de plataforma. Edite a existente.")
        super().save(*args, **kwargs)
    
    @classmethod
    def get_settings(cls):
        """Retorna instância única (cria se não existir)."""
        settings, created = cls.objects.get_or_create(pk=1)
        return settings


class EmailTemplate(TimeStampedUUIDModel, SoftDeleteModel):
    """
    Templates de email do sistema.
    """
    name = models.CharField(_("nome"), max_length=100, unique=True)
    subject = models.CharField(_("assunto"), max_length=200)
    html_content = models.TextField(_("conteúdo HTML"))
    text_content = models.TextField(_("conteúdo texto"), blank=True)
    
    # Variáveis disponíveis (documentação)
    available_variables = models.JSONField(_("variáveis disponíveis"), default=list, blank=True)
    
    is_active = models.BooleanField(_("ativo"), default=True)
    is_system = models.BooleanField(_("sistema"), default=False, help_text=_("Templates de sistema não podem ser excluídos"))
    
    class Meta:
        verbose_name = _("template de email")
        verbose_name_plural = _("templates de email")
        ordering = ["name"]
    
    def __str__(self):
        return self.name


class NotificationTemplate(TimeStampedUUIDModel, SoftDeleteModel):
    """
    Templates de notificação (push, in-app, SMS, WhatsApp).
    """
    class Channel(models.TextChoices):
        EMAIL = "email", _("Email")
        PUSH = "push", _("Push Notification")
        SMS = "sms", _("SMS")
        WHATSAPP = "whatsapp", _("WhatsApp")
        IN_APP = "in_app", _("In-App")
    
    name = models.CharField(_("nome"), max_length=100, unique=True)
    channel = models.CharField(_("canal"), max_length=20, choices=Channel.choices)
    subject = models.CharField(_("assunto/título"), max_length=200, blank=True)
    content = models.TextField(_("conteúdo"))
    
    # Variáveis
    available_variables = models.JSONField(_("variáveis disponíveis"), default=list, blank=True)
    
    is_active = models.BooleanField(_("ativo"), default=True)
    
    class Meta:
        verbose_name = _("template de notificação")
        verbose_name_plural = _("templates de notificação")
        ordering = ["channel", "name"]
    
    def __str__(self):
        return f"{self.get_channel_display()} - {self.name}"


class SystemLog(TimeStampedUUIDModel):
    """
    Logs do sistema (erros, avisos, info).
    """
    class Level(models.TextChoices):
        DEBUG = "debug", _("Debug")
        INFO = "info", _("Info")
        WARNING = "warning", _("Aviso")
        ERROR = "error", _("Erro")
        CRITICAL = "critical", _("Crítico")
    
    level = models.CharField(_("nível"), max_length=10, choices=Level.choices, db_index=True)
    message = models.TextField(_("mensagem"))
    logger_name = models.CharField(_("logger"), max_length=100, blank=True)
    
    # Contexto
    module = models.CharField(_("módulo"), max_length=100, blank=True)
    function = models.CharField(_("função"), max_length=100, blank=True)
    line_number = models.PositiveIntegerField(_("linha"), null=True, blank=True)
    
    # Request info
    request_path = models.CharField(_("caminho da requisição"), max_length=500, blank=True)
    request_method = models.CharField(_("método HTTP"), max_length=10, blank=True)
    user_agent = models.TextField(_("user agent"), blank=True)
    ip_address = models.GenericIPAddressField(_("IP"), blank=True, null=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="system_logs",
        verbose_name=_("usuário"),
    )
    
    # Exception info
    exception_type = models.CharField(_("tipo de exceção"), max_length=100, blank=True)
    exception_message = models.TextField(_("mensagem de exceção"), blank=True)
    traceback = models.TextField(_("traceback"), blank=True)
    
    # Metadados
    extra_data = models.JSONField(_("dados extras"), default=dict, blank=True)
    
    class Meta:
        verbose_name = _("log do sistema")
        verbose_name_plural = _("logs do sistema")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["level", "created_at"]),
            models.Index(fields=["logger_name", "created_at"]),
        ]
    
    def __str__(self):
        return f"[{self.level.upper()}] {self.logger_name}: {self.message[:100]}"


class MaintenanceWindow(TimeStampedUUIDModel):
    """
    Janelas de manutenção programadas.
    """
    name = models.CharField(_("nome"), max_length=200)
    description = models.TextField(_("descrição"), blank=True)
    
    starts_at = models.DateTimeField(_("início"))
    ends_at = models.DateTimeField(_("fim"))
    
    is_active = models.BooleanField(_("ativo"), default=True)
    notify_users = models.BooleanField(_("notificar usuários"), default=True)
    notification_sent = models.BooleanField(_("notificação enviada"), default=False)
    
    # Afeta
    affects_public = models.BooleanField(_("afeta área pública"), default=True)
    affects_merchant = models.BooleanField(_("afeta painel do comerciante"), default=True)
    affects_admin = models.BooleanField(_("afeta painel admin"), default=False)
    
    class Meta:
        verbose_name = _("janela de manutenção")
        verbose_name_plural = _("janelas de manutenção")
        ordering = ["-starts_at"]
    
    def __str__(self):
        return f"{self.name} - {self.starts_at.strftime('%d/%m/%Y %H:%M')}"
    
    @property
    def is_current(self):
        from django.utils import timezone
        now = timezone.now()
        return self.is_active and self.starts_at <= now <= self.ends_at
    
    @property
    def is_upcoming(self):
        from django.utils import timezone
        return self.is_active and self.starts_at > timezone.now()


class APIKey(TimeStampedUUIDModel, SoftDeleteModel):
    """
    Chaves de API para integrações externas.
    """
    name = models.CharField(_("nome"), max_length=100)
    key = models.CharField(_("chave"), max_length=64, unique=True)
    key_hash = models.CharField(_("hash da chave"), max_length=128)  # Armazenar hash
    
    # Permissões
    scopes = models.JSONField(_("escopos"), default=list, blank=True)
    
    # Rate limiting
    rate_limit = models.PositiveIntegerField(_("limite de requisições/hora"), default=1000)
    
    # Status
    is_active = models.BooleanField(_("ativo"), default=True)
    last_used_at = models.DateTimeField(_("último uso"), null=True, blank=True)
    expires_at = models.DateTimeField(_("expira em"), null=True, blank=True)
    
    # Dono
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_api_keys",
        verbose_name=_("criado por"),
    )
    
    class Meta:
        verbose_name = _("chave de API")
        verbose_name_plural = _("chaves de API")
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.name} ({self.key[:8]}...)"
    
    def is_valid(self):
        if not self.is_active or self.is_deleted:
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True