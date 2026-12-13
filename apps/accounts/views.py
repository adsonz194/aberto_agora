"""
Views para o app accounts.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.views.generic import TemplateView, UpdateView, DetailView
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone

from allauth.account.views import LoginView, SignupView, LogoutView, PasswordChangeView
from allauth.mfa.views import TwoFactorSetupView

from apps.accounts.forms import (
    CustomSignupForm, CustomLoginForm, UserProfileForm, 
    MerchantProfileForm, UserAddressForm,
)
from apps.accounts.models import User, UserProfile, UserSession, PasswordResetToken, EmailVerificationToken
from apps.core.exceptions import handle_exceptions


# ==============================================================================
# AUTENTICAÇÃO (ALL AUTH OVERRIDES)
# ==============================================================================

class CustomLoginView(LoginView):
    """View de login customizada."""
    form_class = CustomLoginForm
    template_name = "account/login.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Entrar - Aberto Agora"
        return context


class CustomSignupView(SignupView):
    """View de cadastro customizada."""
    form_class = CustomSignupForm
    template_name = "account/signup.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Criar Conta - Aberto Agora"
        context["TERMS_OF_SERVICE_URL"] = "https://abertoagora.com.br/termos"
        context["PRIVACY_POLICY_URL"] = "https://abertoagora.com.br/privacidade"
        return context


class CustomLogoutView(LogoutView):
    """View de logout customizada."""
    def get(self, request, *args, **kwargs):
        # Limpar sessões do usuário se necessário
        if request.user.is_authenticated:
            UserSession.objects.filter(
                user=request.user,
                session_key=request.session.session_key,
            ).update(is_current=False)
        
        return super().get(request, *args, **kwargs)


# ==============================================================================
# PERFIL DO USUÁRIO
# ==============================================================================

@login_required
def profile_view(request):
    """Visualização do perfil do usuário."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    
    context = {
        "page_title": "Meu Perfil - Aberto Agora",
        "user": request.user,
        "profile": profile,
        "active_sessions": UserSession.objects.filter(
            user=request.user, is_current=True
        ).order_by("-last_activity")[:10],
    }
    return render(request, "account/profile.html", context)


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Edição do perfil do usuário."""
    model = User
    form_class = UserProfileForm
    template_name = "account/profile_edit.html"
    success_url = reverse_lazy("account_profile")
    
    def get_object(self):
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Editar Perfil - Aberto Agora"
        return context
    
    def form_valid(self, form):
        messages.success(self.request, "Perfil atualizado com sucesso!")
        return super().form_valid(form)


class MerchantProfileUpdateView(LoginRequiredMixin, UpdateView):
    """Edição do perfil do comerciante (documentos)."""
    model = User
    form_class = MerchantProfileForm
    template_name = "account/merchant_profile_edit.html"
    success_url = reverse_lazy("merchant_profile")
    
    def get_object(self):
        return self.request.user
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_merchant:
            messages.error(request, "Acesso restrito a comerciantes.")
            return redirect("account_profile")
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Dados do Comerciante - Aberto Agora"
        return context
    
    def form_valid(self, form):
        messages.success(self.request, "Dados do comerciante atualizados!")
        return super().form_valid(form)


class AddressUpdateView(LoginRequiredMixin, UpdateView):
    """Edição do endereço do usuário."""
    model = UserProfile
    form_class = UserAddressForm
    template_name = "account/address_edit.html"
    success_url = reverse_lazy("account_profile")
    
    def get_object(self):
        profile, _ = UserProfile.objects.get_or_create(user=self.request.user)
        return profile
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Endereço - Aberto Agora"
        return context
    
    def form_valid(self, form):
        messages.success(self.request, "Endereço atualizado com sucesso!")
        return super().form_valid(form)


# ==============================================================================
# SESSÕES E SEGURANÇA
# ==============================================================================

@login_required
def sessions_view(request):
    """Gerenciamento de sessões ativas."""
    sessions = UserSession.objects.filter(user=request.user).order_by("-last_activity")
    
    context = {
        "page_title": "Sessões Ativas - Aberto Agora",
        "sessions": sessions,
        "current_session_key": request.session.session_key,
    }
    return render(request, "account/sessions.html", context)


@login_required
@handle_exceptions
def revoke_session(request, session_id):
    """Revoga uma sessão específica."""
    session = get_object_or_404(UserSession, id=session_id, user=request.user)
    
    if session.session_key == request.session.session_key:
        return JsonResponse({
            "error": {"code": "cannot_revoke_current", "message": "Não pode revogar a sessão atual."}
        }, status=400)
    
    session.is_current = False
    session.save(update_fields=["is_current"])
    
    # Invalidar sessão no Django
    from django.contrib.sessions.models import Session
    Session.objects.filter(session_key=session.session_key).delete()
    
    return JsonResponse({"success": True, "message": "Sessão revogada com sucesso."})


@login_required
@handle_exceptions
def revoke_all_sessions(request):
    """Revoga todas as outras sessões."""
    UserSession.objects.filter(user=request.user).exclude(
        session_key=request.session.session_key
    ).update(is_current=False)
    
    # Invalidar sessões no Django
    from django.contrib.sessions.models import Session
    Session.objects.filter(
        session_key__in=UserSession.objects.filter(user=request.user)
        .exclude(session_key=request.session.session_key)
        .values_list("session_key", flat=True)
    ).delete()
    
    return JsonResponse({"success": True, "message": "Todas as outras sessões foram revogadas."})


# ==============================================================================
# PAINEL DO COMERCIANTE - CONTA
# ==============================================================================

class MerchantAccountView(LoginRequiredMixin, TemplateView):
    """Configurações da conta no painel do comerciante."""
    template_name = "merchant/account/settings.html"
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_merchant:
            messages.error(request, "Acesso restrito a comerciantes.")
            return redirect("public:home")
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Configurações da Conta - Painel do Comerciante"
        
        # Estabelecimentos do usuário
        from apps.establishments.models import EstablishmentUser
        context["establishments"] = EstablishmentUser.objects.filter(
            user=self.request.user,
            is_active=True,
        ).select_related("establishment")
        
        return context


class MerchantSecurityView(LoginRequiredMixin, TemplateView):
    """Segurança e 2FA no painel do comerciante."""
    template_name = "merchant/account/security.html"
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_merchant:
            return redirect("public:home")
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Segurança - Painel do Comerciante"
        context["has_2fa"] = self.request.user.totpdevice_set.exists()
        return context


# ==============================================================================
# VERIFICAÇÃO DE EMAIL E RESET DE SENHA (CUSTOM)
# ==============================================================================

class CustomPasswordResetView(View):
    """View customizada para reset de senha via token."""
    template_name = "account/password_reset_custom.html"
    
    def get(self, request, token):
        reset_token = get_object_or_404(PasswordResetToken, token=token)
        
        if not reset_token.is_valid:
            messages.error(request, "Token inválido ou expirado.")
            return redirect("account_reset_password")
        
        context = {
            "page_title": "Redefinir Senha - Aberto Agora",
            "token": token,
            "valid": True,
        }
        return render(request, self.template_name, context)
    
    def post(self, request, token):
        reset_token = get_object_or_404(PasswordResetToken, token=token)
        
        if not reset_token.is_valid:
            return JsonResponse({
                "error": {"code": "invalid_token", "message": "Token inválido ou expirado."}
            }, status=400)
        
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")
        
        if password1 != password2:
            return JsonResponse({
                "error": {"code": "password_mismatch", "message": "As senhas não coincidem."}
            }, status=400)
        
        # Validar senha
        validator = CustomPasswordValidator()
        try:
            validator.validate(password1, reset_token.user)
        except Exception as e:
            return JsonResponse({
                "error": {"code": "weak_password", "message": str(e)}
            }, status=400)
        
        # Atualizar senha
        reset_token.user.set_password(password1)
        reset_token.user.save()
        
        # Marcar token como usado
        reset_token.mark_used()
        
        # Revogar todas as sessões
        UserSession.objects.filter(user=reset_token.user).update(is_current=False)
        from django.contrib.sessions.models import Session
        Session.objects.filter(
            session_key__in=UserSession.objects.filter(user=reset_token.user)
            .values_list("session_key", flat=True)
        ).delete()
        
        messages.success(request, "Senha alterada com sucesso! Faça login com sua nova senha.")
        return JsonResponse({"success": True, "redirect": reverse("account_login")})


class EmailVerificationView(View):
    """Verificação de email via token."""
    
    def get(self, request, token):
        verify_token = get_object_or_404(EmailVerificationToken, token=token)
        
        if not verify_token.is_valid:
            messages.error(request, "Token inválido ou expirado.")
            return redirect("account_email_verification_sent")
        
        # Verificar se email confere
        if verify_token.user.email != verify_token.email:
            messages.error(request, "Token não corresponde ao email do usuário.")
            return redirect("account_email_verification_sent")
        
        # Marcar como verificado
        verify_token.user.is_verified = True
        verify_token.user.email_verified_at = timezone.now()
        verify_token.user.save(update_fields=["is_verified", "email_verified_at"])
        
        verify_token.used = True
        verify_token.used_at = timezone.now()
        verify_token.save(update_fields=["used", "used_at"])
        
        messages.success(request, "Email verificado com sucesso! Bem-vindo ao Aberto Agora.")
        return redirect("account_login")