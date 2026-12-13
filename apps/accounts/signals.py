"""
Signals para o app accounts.
"""
import logging
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Cria perfil do usuário automaticamente."""
    if created:
        from apps.accounts.models import UserProfile
        UserProfile.objects.get_or_create(user=instance)


@receiver(pre_save, sender=settings.AUTH_USER_MODEL)
def track_user_changes(sender, instance, **kwargs):
    """Track mudanças importantes no usuário."""
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            
            # Track role change
            if old_instance.role != instance.role:
                logger.info(
                    f"User role changed: {instance.email} from {old_instance.role} to {instance.role}",
                    extra={
                        "user_id": str(instance.pk),
                        "old_role": old_instance.role,
                        "new_role": instance.role,
                    }
                )
            
            # Track status change
            if old_instance.is_active != instance.is_active:
                logger.info(
                    f"User status changed: {instance.email} to {'active' if instance.is_active else 'inactive'}",
                    extra={
                        "user_id": str(instance.pk),
                        "is_active": instance.is_active,
                    }
                )
        except sender.DoesNotExist:
            pass


@receiver(post_save, sender="accounts.UserSession")
def limit_user_sessions(sender, instance, created, **kwargs):
    """Limita número de sessões simultâneas por usuário."""
    if created and instance.is_current:
        from apps.accounts.models import UserSession
        
        # Manter apenas as 5 sessões mais recentes
        max_sessions = 5
        sessions = UserSession.objects.filter(
            user=instance.user,
            is_current=True,
        ).exclude(pk=instance.pk).order_by("-last_activity")
        
        if sessions.count() >= max_sessions:
            # Marcar as mais antigas como não atuais
            old_sessions = sessions[max_sessions - 1:]
            for sess in old_sessions:
                sess.is_current = False
                sess.save(update_fields=["is_current"])