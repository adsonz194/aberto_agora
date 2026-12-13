"""
Formulários personalizados para autenticação e usuários.
"""
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm
from allauth.account.forms import SignupForm, LoginForm, ResetPasswordForm, ResetPasswordKeyForm
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User, UserRole
from apps.core.validators import CustomPasswordValidator, validate_phone_br, validate_cpf, validate_cnpj


class CustomSignupForm(SignupForm):
    """
    Formulário de cadastro customizado.
    """
    full_name = forms.CharField(
        label=_("Nome completo"),
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-input",
            "placeholder": _("Seu nome completo"),
            "autocomplete": "name",
        }),
    )
    phone = forms.CharField(
        label=_("Telefone/WhatsApp"),
        max_length=20,
        required=False,
        validators=[validate_phone_br],
        widget=forms.TextInput(attrs={
            "class": "form-input",
            "placeholder": _("(DD) 9XXXX-XXXX"),
            "autocomplete": "tel",
        }),
    )
    role = forms.ChoiceField(
        label=_("Tipo de conta"),
        choices=[
            (UserRole.CUSTOMER, _("Consumidor - Quero encontrar estabelecimentos")),
            (UserRole.MERCHANT, _("Comerciante - Quero divulgar meu estabelecimento")),
        ],
        initial=UserRole.CUSTOMER,
        widget=forms.RadioSelect(attrs={
            "class": "form-radio",
        }),
    )
    terms_accepted = forms.BooleanField(
        label=_("Aceito os <a href='{terms_url}' target='_blank'>Termos de Uso</a> e a <a href='{privacy_url}' target='_blank'>Política de Privacidade</a>"),
        required=True,
        widget=forms.CheckboxInput(attrs={
            "class": "form-checkbox",
        }),
    )
    marketing_consent = forms.BooleanField(
        label=_("Desejo receber novidades e ofertas por email"),
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={
            "class": "form-checkbox",
        }),
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remover campo username do allauth
        if "username" in self.fields:
            del self.fields["username"]
        
        # Personalizar campos de senha
        self.fields["password1"].label = _("Senha")
        self.fields["password1"].help_text = _(
            "Mínimo 10 caracteres, com maiúscula, minúscula, número e caractere especial."
        )
        self.fields["password1"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("Crie uma senha forte"),
            "autocomplete": "new-password",
        })
        self.fields["password2"].label = _("Confirmar senha")
        self.fields["password2"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("Confirme sua senha"),
            "autocomplete": "new-password",
        })
        
        # Email field
        self.fields["email"].label = _("Email")
        self.fields["email"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("seu@email.com"),
            "autocomplete": "email",
        })
    
    def clean_terms_accepted(self):
        terms = self.cleaned_data.get("terms_accepted")
        if not terms:
            raise forms.ValidationError(_("Você deve aceitar os termos para continuar."))
        return terms
    
    def save(self, request):
        user = super().save(request)
        user.full_name = self.cleaned_data["full_name"]
        user.phone = self.cleaned_data["phone"]
        user.role = self.cleaned_data["role"]
        user.marketing_consent = self.cleaned_data.get("marketing_consent", False)
        if user.marketing_consent:
            user.marketing_consent_at = timezone.now()
        user.data_processing_consent = True
        user.data_processing_consent_at = timezone.now()
        user.save()
        return user


class CustomLoginForm(LoginForm):
    """
    Formulário de login customizado.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields["login"].label = _("Email")
        self.fields["login"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("seu@email.com"),
            "autocomplete": "email",
            "type": "email",
        })
        
        self.fields["password"].label = _("Senha")
        self.fields["password"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("Sua senha"),
            "autocomplete": "current-password",
        })
        
        self.fields["remember"].label = _("Lembrar-me")
        self.fields["remember"].widget.attrs.update({
            "class": "form-checkbox",
        })


class CustomResetPasswordForm(ResetPasswordForm):
    """
    Formulário de solicitação de reset de senha.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields["email"].label = _("Email")
        self.fields["email"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("seu@email.com"),
            "autocomplete": "email",
        })


class CustomResetPasswordKeyForm(ResetPasswordKeyForm):
    """
    Formulário de definição de nova senha.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields["password1"].label = _("Nova senha")
        self.fields["password1"].help_text = _(
            "Mínimo 10 caracteres, com maiúscula, minúscula, número e caractere especial."
        )
        self.fields["password1"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("Nova senha"),
            "autocomplete": "new-password",
        })
        
        self.fields["password2"].label = _("Confirmar nova senha")
        self.fields["password2"].widget.attrs.update({
            "class": "form-input",
            "placeholder": _("Confirme a nova senha"),
            "autocomplete": "new-password",
        })


class UserProfileForm(forms.ModelForm):
    """
    Formulário de edição de perfil.
    """
    class Meta:
        model = User
        fields = [
            "full_name", "phone", "avatar", 
            "language", "timezone",
            "email_notifications", "sms_notifications", "whatsapp_notifications",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-input"}),
            "phone": forms.TextInput(attrs={"class": "form-input", "placeholder": "(DD) 9XXXX-XXXX"}),
            "avatar": forms.ClearableFileInput(attrs={"class": "form-file-input"}),
            "language": forms.Select(attrs={"class": "form-select"}),
            "timezone": forms.Select(attrs={"class": "form-select"}),
            "email_notifications": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            "sms_notifications": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            "whatsapp_notifications": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
        }


class MerchantProfileForm(forms.ModelForm):
    """
    Formulário de perfil do comerciante (documentos).
    """
    class Meta:
        model = User
        fields = ["cpf", "cnpj"]
        widgets = {
            "cpf": forms.TextInput(attrs={
                "class": "form-input", 
                "placeholder": "000.000.000-00",
                "data-mask": "cpf",
            }),
            "cnpj": forms.TextInput(attrs={
                "class": "form-input", 
                "placeholder": "00.000.000/0000-00",
                "data-mask": "cnpj",
            }),
        }


class UserAddressForm(forms.ModelForm):
    """
    Formulário de endereço do usuário.
    """
    class Meta:
        from apps.accounts.models import UserProfile
        model = UserProfile
        fields = [
            "address_street", "address_number", "address_complement",
            "address_neighborhood", "address_city", "address_state", "address_zipcode",
        ]
        widgets = {
            "address_street": forms.TextInput(attrs={"class": "form-input"}),
            "address_number": forms.TextInput(attrs={"class": "form-input"}),
            "address_complement": forms.TextInput(attrs={"class": "form-input"}),
            "address_neighborhood": forms.TextInput(attrs={"class": "form-input"}),
            "address_city": forms.TextInput(attrs={"class": "form-input"}),
            "address_state": forms.Select(attrs={"class": "form-select"}),
            "address_zipcode": forms.TextInput(attrs={"class": "form-input", "placeholder": "00000-000", "data-mask": "cep"}),
        }