# apps/accounts/tasks.py
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_email_task(self, subject, template, context, recipient, from_email=None):
    """Envia email assíncrono usando template"""
    try:
        from_email = from_email or settings.DEFAULT_FROM_EMAIL
        
        # Renderizar HTML
        html_message = render_to_string(f"emails/{template}.html", context)
        text_message = render_to_string(f"emails/{template}.txt", context)
        
        send_mail(
            subject=subject,
            message=text_message,
            from_email=from_email,
            recipient_list=[recipient],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Email sent to {recipient}: {subject}")
        
    except Exception as e:
        logger.error(f"Failed to send email to {recipient}: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3)
def send_verification_email(self, user_id, code):
    """Envia código de verificação de email"""
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    try:
        user = User.objects.get(id=user_id)
        
        send_email_task.delay(
            subject="Código de Verificação - Aberto Agora",
            template="verification_code",
            context={
                "user_name": user.full_name,
                "code": code,
                "expires_minutes": 15,
            },
            recipient=user.email,
        )
    except Exception as e:
        logger.error(f"Failed to send verification email: {e}")
        raise


@shared_task(bind=True, max_retries=3)
def send_password_reset_email(self, user_id, code):
    """Envia código de reset de senha"""
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    try:
        user = User.objects.get(id=user_id)
        
        send_email_task.delay(
            subject="Código de Redefinição de Senha - Aberto Agora",
            template="password_reset_code",
            context={
                "user_name": user.full_name,
                "code": code,
                "expires_minutes": 15,
            },
            recipient=user.email,
        )
    except Exception as e:
        logger.error(f"Failed to send password reset email: {e}")
        raise


@shared_task(bind=True, max_retries=3)
def send_welcome_email(self, user_id):
    """Envia email de boas-vindas após verificação"""
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    try:
        user = User.objects.get(id=user_id)
        
        send_email_task.delay(
            subject="Bem-vindo ao Aberto Agora!",
            template="welcome",
            context={
                "user_name": user.full_name,
                "role": user.get_role_display(),
                "dashboard_url": f"{settings.FRONTEND_URL}/painel/",
            },
            recipient=user.email,
        )
    except Exception as e:
        logger.error(f"Failed to send welcome email: {e}")
        raise