"""
Adapters personalizados para django-allauth.
"""
from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.utils import perform_login
from django.contrib.auth import get_user_model
from django.shortcuts import resolve_url
from django.conf import settings
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class CustomAccountAdapter(DefaultAccountAdapter):
    """
    Adapter customizado para comportamentos de autenticação.
    """
    
    def is_open_for_signup(self, request):
        """Verifica se cadastro está aberto."""
        return getattr(settings, "ACCOUNT_SIGNUP_OPEN", True)
    
    def get_login_redirect_url(self, request):
        """URL de redirecionamento após login."""
        # Verificar subdomínio
        subdomain = getattr(request, "subdomain", None)
        
        if subdomain == settings.ADMIN_SUBDOMAIN:
            return resolve_url("admin:dashboard")
        elif subdomain == settings.MERCHANT_SUBDOMAIN:
            return resolve_url("merchant:dashboard")
        
        # Verificar role do usuário
        user = request.user
        if user.is_authenticated:
            if user.is_admin:
                return resolve_url("admin:dashboard")
            elif user.is_merchant:
                return resolve_url("merchant:dashboard")
        
        return resolve_url("public:home")
    
    def get_signup_redirect_url(self, request):
        """URL de redirecionamento após cadastro."""
        return self.get_login_redirect_url(request)
    
    def get_logout_redirect_url(self, request):
        """URL de redirecionamento após logout."""
        return resolve_url("public:home")
    
    def send_confirmation_mail(self, request, emailconfirmation, signup):
        """Personaliza email de confirmação."""
        # Adicionar contexto extra
        ctx = {
            "user": emailconfirmation.email_address.user,
            "activate_url": self.get_email_confirmation_url(request, emailconfirmation),
            "site_name": "Aberto Agora",
            "support_email": settings.DEFAULT_FROM_EMAIL,
        }
        
        if signup:
            email_template = "account/email/email_confirmation_signup"
        else:
            email_template = "account/email/email_confirmation"
        
        self.send_mail(email_template, emailconfirmation.email_address.email, ctx)
    
    def send_password_reset_mail(self, request, user):
        """Personaliza email de reset de senha."""
        from apps.accounts.models import PasswordResetToken
        import secrets
        
        # Criar token seguro
        token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timezone.timedelta(hours=24)
        
        PasswordResetToken.objects.create(
            user=user,
            token=token,
            expires_at=expires_at,
            ip_address=self.get_client_ip(request),
        )
        
        ctx = {
            "user": user,
            "reset_url": request.build_absolute_uri(f"/accounts/password/reset/key/{token}/"),
            "site_name": "Aberto Agora",
            "support_email": settings.DEFAULT_FROM_EMAIL,
            "expires_hours": 24,
        }
        
        self.send_mail("account/email/password_reset", user.email, ctx)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")
    
    def authenticate(self, request, **credentials):
        """Autenticação customizada."""
        # Permitir login com email case-insensitive
        email = credentials.get("email", "").lower()
        password = credentials.get("password", "")
        
        if email and password:
            try:
                user = User.objects.get(email__iexact=email)
                if user.check_password(password) and self.user_can_authenticate(user):
                    return user
            except User.DoesNotExist:
                # Registrar tentativa falhada
                from apps.accounts.models import LoginAttempt
                LoginAttempt.objects.create(
                    email=email,
                    ip_address=self.get_client_ip(request),
                    user_agent=request.META.get("HTTP_USER_AGENT", ""),
                    status=LoginAttempt.Status.FAILED,
                    failure_reason="invalid_credentials",
                )
        
        return None
    
    def user_can_authenticate(self, user):
        """Verifica se usuário pode autenticar."""
        return user.is_active and not user.is_deleted
    
    def add_message(self, request, level, message_template, message_context=None, extra_tags=""):
        """Personaliza mensagens."""
        # Adicionar tags CSS para Tailwind
        if level == "success":
            extra_tags += " alert-success"
        elif level == "error":
            extra_tags += " alert-error"
        elif level == "warning":
            extra_tags += " alert-warning"
        elif level == "info":
            extra_tags += " alert-info"
        
        return super().add_message(request, level, message_template, message_context, extra_tags)
    
    def respond_user_inactive(self, request, user):
        """Resposta para usuário inativo."""
        from apps.accounts.models import LoginAttempt
        LoginAttempt.objects.create(
            email=user.email,
            ip_address=self.get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            status=LoginAttempt.Status.BLOCKED,
            failure_reason="inactive_account",
        )
        return super().respond_user_inactive(request, user)
    
    def pre_login(self, request, user, **kwargs):
        """Hook antes do login."""
        # Atualizar último IP de login
        user.last_login_ip = self.get_client_ip(request)
        user.save(update_fields=["last_login_ip"])
        
        # Registrar tentativa bem-sucedida
        from apps.accounts.models import LoginAttempt
        LoginAttempt.objects.create(
            email=user.email,
            ip_address=self.get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            status=LoginAttempt.Status.SUCCESS,
        )


# Import timezone
from django.utils import timezone