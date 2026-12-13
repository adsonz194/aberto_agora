"""
Exceções personalizadas para o Aberto Agora.
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


class AbertoAgoraException(Exception):
    """Exceção base para o projeto."""
    default_message = "Ocorreu um erro inesperado."
    default_code = "internal_error"
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    
    def __init__(self, message=None, code=None, status_code=None, extra=None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        self.status_code = status_code or self.status_code
        self.extra = extra or {}
        super().__init__(self.message)


class ValidationError(AbertoAgoraException):
    """Erro de validação de dados."""
    default_message = "Dados inválidos."
    default_code = "validation_error"
    status_code = status.HTTP_400_BAD_REQUEST


class PermissionDeniedError(AbertoAgoraException):
    """Erro de permissão negada."""
    default_message = "Você não tem permissão para realizar esta ação."
    default_code = "permission_denied"
    status_code = status.HTTP_403_FORBIDDEN


class NotFoundError(AbertoAgoraException):
    """Recurso não encontrado."""
    default_message = "Recurso não encontrado."
    default_code = "not_found"
    status_code = status.HTTP_404_NOT_FOUND


class ConflictError(AbertoAgoraException):
    """Conflito de dados (ex: duplicata)."""
    default_message = "Conflito com dados existentes."
    default_code = "conflict"
    status_code = status.HTTP_409_CONFLICT


class SubscriptionError(AbertoAgoraException):
    """Erro relacionado a assinaturas."""
    default_message = "Erro na assinatura."
    default_code = "subscription_error"
    status_code = status.HTTP_402_PAYMENT_REQUIRED


class PaymentError(AbertoAgoraException):
    """Erro de processamento de pagamento."""
    default_message = "Erro no processamento do pagamento."
    default_code = "payment_error"
    status_code = status.HTTP_402_PAYMENT_REQUIRED


class EstablishmentInactiveError(AbertoAgoraException):
    """Estabelecimento inativo ou suspenso."""
    default_message = "Estabelecimento não está ativo."
    default_code = "establishment_inactive"
    status_code = status.HTTP_403_FORBIDDEN


class QuotaExceededError(AbertoAgoraException):
    """Cota excedida (ex: limite de produtos, imagens)."""
    default_message = "Limite excedido."
    default_code = "quota_exceeded"
    status_code = status.HTTP_429_TOO_MANY_REQUESTS


class ExternalServiceError(AbertoAgoraException):
    """Erro em serviço externo (Cloudinary, WhatsApp, Pagamento)."""
    default_message = "Erro em serviço externo."
    default_code = "external_service_error"
    status_code = status.HTTP_502_BAD_GATEWAY


class RateLimitError(AbertoAgoraException):
    """Rate limit excedido."""
    default_message = "Muitas requisições. Tente novamente mais tarde."
    default_code = "rate_limit_exceeded"
    status_code = status.HTTP_429_TOO_MANY_REQUESTS


# ==============================================================================
# HANDLER DE EXCEÇÕES PARA DRF
# ==============================================================================
def custom_exception_handler(exc, context):
    """
    Handler personalizado para exceções do Django REST Framework.
    Converte exceções customizadas em respostas JSON padronizadas.
    """
    # Chamar handler padrão do DRF primeiro
    response = exception_handler(exc, context)
    
    # Se for nossa exceção customizada
    if isinstance(exc, AbertoAgoraException):
        return Response(
            {
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "extra": exc.extra,
                }
            },
            status=exc.status_code,
        )
    
    # Se DRF já tratou, retornar resposta padrão
    if response is not None:
        # Padronizar formato de erro do DRF
        if isinstance(response.data, dict):
            if "detail" in response.data:
                response.data = {
                    "error": {
                        "code": getattr(exc, "default_code", "error"),
                        "message": str(response.data["detail"]),
                    }
                }
            elif "non_field_errors" in response.data:
                response.data = {
                    "error": {
                        "code": "validation_error",
                        "message": response.data["non_field_errors"][0],
                    }
                }
        return response
    
    # Erro não tratado - logar e retornar 500
    logger.exception("Unhandled exception", exc_info=exc, extra={"context": context})
    
    return Response(
        {
            "error": {
                "code": "internal_error",
                "message": "Ocorreu um erro interno. Nossa equipe foi notificada.",
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


# ==============================================================================
# DECORATOR PARA VIEWS BASEADAS EM FUNÇÃO
# ==============================================================================
from functools import wraps
from django.http import JsonResponse


def handle_exceptions(view_func):
    """
    Decorator para capturar exceções customizadas em views FBV.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except AbertoAgoraException as e:
            return JsonResponse(
                {
                    "error": {
                        "code": e.code,
                        "message": e.message,
                        "extra": e.extra,
                    }
                },
                status=e.status_code,
            )
        except Exception as e:
            logger.exception("Unhandled exception in view", exc_info=e)
            return JsonResponse(
                {
                    "error": {
                        "code": "internal_error",
                        "message": "Ocorreu um erro interno.",
                    }
                },
                status=500,
            )
    return wrapper