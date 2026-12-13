"""
Validadores personalizados para o Aberto Agora.
"""
import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator


# ==============================================================================
# VALIDADORES DE DOCUMENTOS BRASILEIROS
# ==============================================================================

def validate_cpf(value):
    """Valida CPF brasileiro."""
    # Remove caracteres não numéricos
    cpf = re.sub(r"\D", "", value)
    
    if len(cpf) != 11:
        raise ValidationError(
            _("CPF deve conter 11 dígitos."),
            code="invalid_cpf",
        )
    
    # Verifica se todos os dígitos são iguais
    if cpf == cpf[0] * 11:
        raise ValidationError(
            _("CPF inválido."),
            code="invalid_cpf",
        )
    
    # Validação dos dígitos verificadores
    def calculate_digit(cpf, weights):
        total = sum(int(cpf[i]) * weights[i] for i in range(len(weights)))
        remainder = total % 11
        return 0 if remainder < 2 else 11 - remainder
    
    weights1 = [10, 9, 8, 7, 6, 5, 4, 3, 2]
    weights2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
    
    digit1 = calculate_digit(cpf, weights1)
    digit2 = calculate_digit(cpf, weights2)
    
    if int(cpf[9]) != digit1 or int(cpf[10]) != digit2:
        raise ValidationError(
            _("CPF inválido."),
            code="invalid_cpf",
        )


def validate_cnpj(value):
    """Valida CNPJ brasileiro."""
    # Remove caracteres não numéricos
    cnpj = re.sub(r"\D", "", value)
    
    if len(cnpj) != 14:
        raise ValidationError(
            _("CNPJ deve conter 14 dígitos."),
            code="invalid_cnpj",
        )
    
    # Verifica se todos os dígitos são iguais
    if cnpj == cnpj[0] * 14:
        raise ValidationError(
            _("CNPJ inválido."),
            code="invalid_cnpj",
        )
    
    # Validação dos dígitos verificadores
    def calculate_digit(cnpj, weights):
        total = sum(int(cnpj[i]) * weights[i] for i in range(len(weights)))
        remainder = total % 11
        return 0 if remainder < 2 else 11 - remainder
    
    weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    
    digit1 = calculate_digit(cnpj, weights1)
    digit2 = calculate_digit(cnpj, weights2)
    
    if int(cnpj[12]) != digit1 or int(cnpj[13]) != digit2:
        raise ValidationError(
            _("CNPJ inválido."),
            code="invalid_cnpj",
        )


def validate_phone_br(value):
    """Valida telefone brasileiro."""
    # Remove caracteres não numéricos
    phone = re.sub(r"\D", "", value)
    
    # Aceita: (xx) xxxx-xxxx, (xx) xxxxx-xxxx, (xx) xxxxxxxxx
    if len(phone) not in [10, 11]:
        raise ValidationError(
            _("Telefone deve conter 10 ou 11 dígitos (com DDD)."),
            code="invalid_phone",
        )
    
    # DDD válido (11 a 99)
    ddd = int(phone[:2])
    if ddd < 11 or ddd > 99:
        raise ValidationError(
            _("DDD inválido."),
            code="invalid_ddd",
        )


def validate_cep(value):
    """Valida CEP brasileiro."""
    cep = re.sub(r"\D", "", value)
    
    if len(cep) != 8:
        raise ValidationError(
            _("CEP deve conter 8 dígitos."),
            code="invalid_cep",
        )


# ==============================================================================
# VALIDADORES DE ARQUIVOS/IMAGENS
# ==============================================================================

def validate_image_file(value):
    """Valida arquivo de imagem."""
    from django.conf import settings
    
    # Tamanho máximo (padrão 5MB)
    max_size = getattr(settings, "MAX_IMAGE_SIZE", 5 * 1024 * 1024)
    if value.size > max_size:
        raise ValidationError(
            _("Arquivo muito grande. Tamanho máximo: %(max_size)s MB."),
            params={"max_size": max_size / (1024 * 1024)},
            code="file_too_large",
        )
    
    # Tipos permitidos
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if hasattr(value, "content_type") and value.content_type not in allowed_types:
        raise ValidationError(
            _("Tipo de arquivo não permitido. Use JPEG, PNG, WebP ou GIF."),
            code="invalid_file_type",
        )


def validate_document_file(value):
    """Valida arquivo de documento (PDF)."""
    from django.conf import settings
    
    max_size = getattr(settings, "MAX_DOCUMENT_SIZE", 10 * 1024 * 1024)
    if value.size > max_size:
        raise ValidationError(
            _("Arquivo muito grande. Tamanho máximo: %(max_size)s MB."),
            params={"max_size": max_size / (1024 * 1024)},
            code="file_too_large",
        )
    
    allowed_types = ["application/pdf"]
    if hasattr(value, "content_type") and value.content_type not in allowed_types:
        raise ValidationError(
            _("Apenas arquivos PDF são permitidos."),
            code="invalid_file_type",
        )


# ==============================================================================
# VALIDADORES DE NEGÓCIO
# ==============================================================================

def validate_slug_unique_per_establishment(model_class, establishment, slug, instance=None):
    """Valida slug único por estabelecimento."""
    queryset = model_class.objects.filter(establishment=establishment, slug=slug)
    if instance:
        queryset = queryset.exclude(pk=instance.pk)
    if queryset.exists():
        raise ValidationError(
            _("Já existe um item com este identificador neste estabelecimento."),
            code="duplicate_slug",
        )


def validate_positive_price(value):
    """Valida preço positivo."""
    from decimal import Decimal
    if value < Decimal("0.01"):
        raise ValidationError(
            _("Preço deve ser maior que zero."),
            code="invalid_price",
        )


def validate_percentage(value):
    """Valida porcentagem (0-100)."""
    if value < 0 or value > 100:
        raise ValidationError(
            _("Porcentagem deve estar entre 0 e 100."),
            code="invalid_percentage",
        )


def validate_business_hours(value):
    """Valida formato de horário comercial (HH:MM)."""
    if not re.match(r"^([01]?[0-9]|2[0-3]):[0-5][0-9]$", value):
        raise ValidationError(
            _("Formato de horário inválido. Use HH:MM (24h)."),
            code="invalid_time_format",
        )


# ==============================================================================
# VALIDADORES DE SENHA PERSONALIZADOS
# ==============================================================================

class CustomPasswordValidator:
    """
    Validador de senha personalizado para o Aberto Agora.
    """
    def __init__(self, min_length=10):
        self.min_length = min_length
    
    def validate(self, password, user=None):
        errors = []
        
        if len(password) < self.min_length:
            errors.append(
                ValidationError(
                    _("A senha deve ter pelo menos %(min_length)d caracteres."),
                    code="password_too_short",
                    params={"min_length": self.min_length},
                )
            )
        
        # Verifica se tem pelo menos uma letra maiúscula
        if not re.search(r"[A-Z]", password):
            errors.append(
                ValidationError(
                    _("A senha deve conter pelo menos uma letra maiúscula."),
                    code="password_no_uppercase",
                )
            )
        
        # Verifica se tem pelo menos uma letra minúscula
        if not re.search(r"[a-z]", password):
            errors.append(
                ValidationError(
                    _("A senha deve conter pelo menos uma letra minúscula."),
                    code="password_no_lowercase",
                )
            )
        
        # Verifica se tem pelo menos um número
        if not re.search(r"\d", password):
            errors.append(
                ValidationError(
                    _("A senha deve conter pelo menos um número."),
                    code="password_no_digit",
                )
            )
        
        # Verifica se tem pelo menos um caractere especial
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            errors.append(
                ValidationError(
                    _("A senha deve conter pelo menos um caractere especial."),
                    code="password_no_special",
                )
            )
        
        # Verifica sequências comuns
        common_patterns = [
            "123456", "abcdef", "qwerty", "password", "senha",
            "aberto", "agora", "2024", "2025", "2026",
        ]
        password_lower = password.lower()
        for pattern in common_patterns:
            if pattern in password_lower:
                errors.append(
                    ValidationError(
                        _("A senha contém padrões muito comuns."),
                        code="password_common_pattern",
                    )
                )
                break
        
        if errors:
            raise ValidationError(errors)
    
    def get_help_text(self):
        return _(
            "A senha deve ter pelo menos %(min_length)d caracteres, "
            "incluindo maiúscula, minúscula, número e caractere especial."
        ) % {"min_length": self.min_length}


# ==============================================================================
# REGEX VALIDATORS REUTILIZÁVEIS
# ==============================================================================

slug_validator = RegexValidator(
    regex=r"^[a-z0-9-]+$",
    message=_("Slug deve conter apenas letras minúsculas, números e hífens."),
    code="invalid_slug",
)

color_hex_validator = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message=_("Cor deve estar no formato hexadecimal (ex: #FF0000)."),
    code="invalid_color",
)

whatsapp_validator = RegexValidator(
    regex=r"^\+?55\d{10,11}$",
    message=_("WhatsApp deve estar no formato +55DDXXXXXXXXX."),
    code="invalid_whatsapp",
)