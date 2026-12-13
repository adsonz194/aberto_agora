"""
Views administrativas para gerenciamento de usuários.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.mixins import UserPassesTestMixin
from django.views import View
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Q, Count
from django.core.paginator import Paginator

from apps.accounts.models import User, UserSession, LoginAttempt
from apps.accounts.forms import UserProfileForm, MerchantProfileForm
from apps.core.exceptions import handle_exceptions


class AdminRequiredMixin(UserPassesTestMixin):
    """Mixin para verificar se é admin."""
    def test_func(self):
        return self.request.user.is_admin
    
    def handle_no_permission(self):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied


class AdminUserListView(AdminRequiredMixin, ListView):
    """Lista de usuários no painel admin."""
    model = User
    template_name = "admin/users/list.html"
    context_object_name = "users"
    paginate_by = 25
    ordering = ["-created_at"]
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related("profile").annotate(
            establishments_count=Count("establishment_users", distinct=True),
        )
        
        # Filtros
        search = self.request.GET.get("q")
        if search:
            queryset = queryset.filter(
                Q(email__icontains=search) |
                Q(full_name__icontains=search) |
                Q(phone__icontains=search)
            )
        
        role = self.request.GET.get("role")
        if role:
            queryset = queryset.filter(role=role)
        
        status = self.request.GET.get("status")
        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        elif status == "verified":
            queryset = queryset.filter(is_verified=True)
        elif status == "unverified":
            queryset = queryset.filter(is_verified=False)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Gerenciar Usuários - Painel Administrativo"
        context["roles"] = User.UserRole.choices
        context["current_filters"] = {
            "q": self.request.GET.get("q", ""),
            "role": self.request.GET.get("role", ""),
            "status": self.request.GET.get("status", ""),
        }
        context["stats"] = {
            "total": User.objects.count(),
            "active": User.objects.filter(is_active=True).count(),
            "merchants": User.objects.filter(role__in=[User.UserRole.MERCHANT, User.UserRole.MANAGER]).count(),
            "customers": User.objects.filter(role=User.UserRole.CUSTOMER).count(),
            "unverified": User.objects.filter(is_verified=False).count(),
        }
        return context


class AdminUserCreateView(AdminRequiredMixin, CreateView):
    """Criar usuário no painel admin."""
    model = User
    form_class = UserProfileForm
    template_name = "admin/users/form.html"
    success_url = reverse_lazy("admin_users:list")
    
    def get_form_class(self):
        # Adicionar campos de role e senha
        from django import forms
        
        class AdminUserForm(UserProfileForm):
            role = forms.ChoiceField(
                choices=User.UserRole.choices,
                initial=User.UserRole.CUSTOMER,
                widget=forms.Select(attrs={"class": "form-select"}),
            )
            password1 = forms.CharField(
                label="Senha",
                widget=forms.PasswordInput(attrs={"class": "form-input", "autocomplete": "new-password"}),
                help_text="Mínimo 10 caracteres com maiúscula, minúscula, número e caractere especial.",
            )
            password2 = forms.CharField(
                label="Confirmar senha",
                widget=forms.PasswordInput(attrs={"class": "form-input", "autocomplete": "new-password"}),
            )
            
            class Meta(UserProfileForm.Meta):
                fields = UserProfileForm.Meta.fields + ["role"]
        
        return AdminUserForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Novo Usuário - Painel Administrativo"
        context["is_create"] = True
        return context
    
    def form_valid(self, form):
        # Validar senhas
        if form.cleaned_data["password1"] != form.cleaned_data["password2"]:
            form.add_error("password2", "As senhas não coincidem.")
            return self.form_invalid(form)
        
        user = form.save(commit=False)
        user.set_password(form.cleaned_data["password1"])
        user.role = form.cleaned_data["role"]
        user.is_verified = True  # Admin cria usuários já verificados
        user.email_verified_at = timezone.now()
        user.data_processing_consent = True
        user.data_processing_consent_at = timezone.now()
        user.save()
        
        messages.success(self.request, f"Usuário {user.email} criado com sucesso!")
        return redirect(self.success_url)


class AdminUserDetailView(AdminRequiredMixin, DetailView):
    """Detalhes do usuário no painel admin."""
    model = User
    template_name = "admin/users/detail.html"
    context_object_name = "user_obj"
    pk_url_kwarg = "pk"
    
    def get_queryset(self):
        return super().get_queryset().select_related("profile").prefetch_related(
            "establishment_users__establishment",
            "sessions_tracked",
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Usuário: {self.object.email} - Painel Administrativo"
        
        # Sessões ativas
        context["active_sessions"] = UserSession.objects.filter(
            user=self.object, is_current=True
        ).order_by("-last_activity")
        
        # Tentativas de login recentes
        context["login_attempts"] = LoginAttempt.objects.filter(
            email=self.object.email
        ).order_by("-created_at")[:20]
        
        # Estabelecimentos
        context["establishments"] = self.object.establishment_users.select_related(
            "establishment"
        ).filter(is_active=True)
        
        return context


class AdminUserUpdateView(AdminRequiredMixin, UpdateView):
    """Editar usuário no painel admin."""
    model = User
    form_class = UserProfileForm
    template_name = "admin/users/form.html"
    pk_url_kwarg = "pk"
    
    def get_form_class(self):
        from django import forms
        
        class AdminUserEditForm(UserProfileForm):
            role = forms.ChoiceField(
                choices=User.UserRole.choices,
                widget=forms.Select(attrs={"class": "form-select"}),
            )
            is_active = forms.BooleanField(
                required=False,
                widget=forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            )
            is_verified = forms.BooleanField(
                required=False,
                widget=forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            )
            
            class Meta(UserProfileForm.Meta):
                fields = UserProfileForm.Meta.fields + ["role", "is_active", "is_verified"]
        
        return AdminUserEditForm
    
    def get_success_url(self):
        return reverse("admin_users:detail", kwargs={"pk": self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Editar: {self.object.email} - Painel Administrativo"
        return context
    
    def form_valid(self, form):
        messages.success(self.request, "Usuário atualizado com sucesso!")
        return super().form_valid(form)


class AdminUserDeleteView(AdminRequiredMixin, DeleteView):
    """Excluir usuário (soft delete) no painel admin."""
    model = User
    template_name = "admin/users/confirm_delete.html"
    success_url = reverse_lazy("admin_users:list")
    pk_url_kwarg = "pk"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Excluir: {self.object.email} - Painel Administrativo"
        return context
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        
        # Soft delete
        self.object.is_deleted = True
        self.object.deleted_at = timezone.now()
        self.object.is_active = False
        self.object.save(update_fields=["is_deleted", "deleted_at", "is_active"])
        
        # Revogar sessões
        UserSession.objects.filter(user=self.object).update(is_current=False)
        
        messages.success(request, f"Usuário {self.object.email} excluído com sucesso.")
        return redirect(self.success_url)


@staff_member_required
@handle_exceptions
def admin_user_toggle_active(request, pk):
    """Ativa/desativa usuário via AJAX."""
    user = get_object_or_404(User, pk=pk)
    
    if user == request.user:
        return JsonResponse({
            "error": {"code": "self_toggle", "message": "Não pode desativar a si mesmo."}
        }, status=400)
    
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    
    if not user.is_active:
        # Revogar sessões
        UserSession.objects.filter(user=user).update(is_current=False)
    
    return JsonResponse({
        "success": True,
        "is_active": user.is_active,
        "message": f"Usuário {'ativado' if user.is_active else 'desativado'} com sucesso."
    })


@staff_member_required
@handle_exceptions
def admin_user_impersonate(request, pk):
    """Impersonar usuário (login como)."""
    user = get_object_or_404(User, pk=pk)
    
    if not request.user.is_superuser:
        return JsonResponse({
            "error": {"code": "permission_denied", "message": "Apenas superusuários podem impersonar."}
        }, status=403)
    
    if user == request.user:
        return JsonResponse({
            "error": {"code": "self_impersonate", "message": "Não pode impersonar a si mesmo."}
        }, status=400)
    
    # Realizar login
    from django.contrib.auth import login
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    
    messages.info(request, f"Impersonando {user.email}. Clique no avatar para voltar.")
    return redirect("public:home")


class AdminUserSessionsView(AdminRequiredMixin, DetailView):
    """Ver sessões do usuário."""
    model = User
    template_name = "admin/users/sessions.html"
    pk_url_kwarg = "pk"
    context_object_name = "user_obj"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Sessões de {self.object.email} - Painel Administrativo"
        context["sessions"] = UserSession.objects.filter(
            user=self.object
        ).order_by("-last_activity")
        return context


class AdminUserExportView(AdminRequiredMixin, View):
    """Exportar usuários (CSV/Excel)."""
    
    def get(self, request):
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="users_{timezone.now().strftime("%Y%m%d")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            "ID", "Email", "Nome", "Telefone", "Papel", "Ativo", 
            "Verificado", "Criado em", "Último login", "Estabelecimentos"
        ])
        
        users = User.objects.select_related("profile").annotate(
            est_count=Count("establishment_users")
        ).iterator()
        
        for user in users:
            writer.writerow([
                user.pk, user.email, user.full_name, user.phone,
                user.get_role_display(), "Sim" if user.is_active else "Não",
                "Sim" if user.is_verified else "Não",
                user.created_at.strftime("%d/%m/%Y %H:%M"),
                user.last_login.strftime("%d/%m/%Y %H:%M") if user.last_login else "Nunca",
                user.est_count,
            ])
        
        return response