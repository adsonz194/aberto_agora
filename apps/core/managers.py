"""
Managers personalizados para o Aberto Agora.
"""
from django.db import models
from django.utils import timezone


class ActiveManager(models.Manager):
    """
    Manager que retorna apenas objetos ativos (não deletados).
    """
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
    
    def all_with_deleted(self):
        return super().get_queryset()
    
    def deleted_only(self):
        return super().get_queryset().filter(is_deleted=True)


class PublishedManager(models.Manager):
    """
    Manager que retorna apenas objetos publicados.
    """
    def get_queryset(self):
        return super().get_queryset().filter(
            status="published",
            published_at__lte=timezone.now(),
        )


class EstablishmentManager(models.Manager):
    """
    Manager base para modelos que pertencem a estabelecimentos.
    """
    def for_establishment(self, establishment):
        return self.get_queryset().filter(establishment=establishment)
    
    def for_user_establishments(self, user):
        """Retorna objetos dos estabelecimentos que o usuário gerencia."""
        from apps.establishments.models import EstablishmentUser
        user_establishments = EstablishmentUser.objects.filter(
            user=user,
            is_active=True,
        ).values_list("establishment_id", flat=True)
        return self.get_queryset().filter(establishment_id__in=user_establishments)


class EstablishmentActiveManager(EstablishmentManager, ActiveManager):
    """
    Manager combinado: estabelecimento + ativo.
    """
    pass


class EstablishmentPublishedManager(EstablishmentManager, PublishedManager):
    """
    Manager combinado: estabelecimento + publicado.
    """
    pass


class AnalyticsManager(models.Manager):
    """
    Manager para eventos de analytics.
    """
    def track_event(self, event_type, establishment=None, user=None, 
                    session_key=None, metadata=None, request=None):
        """Registra um evento de analytics."""
        from apps.analytics.models import AnalyticsEvent
        
        data = {
            "event_type": event_type,
            "metadata": metadata or {},
        }
        
        if establishment:
            data["establishment"] = establishment
        if user and user.is_authenticated:
            data["user"] = user
        if session_key:
            data["session_key"] = session_key
        if request:
            data["ip_address"] = self.get_client_ip(request)
            data["user_agent"] = request.META.get("HTTP_USER_AGENT", "")
            data["referrer"] = request.META.get("HTTP_REFERER", "")
            data["url"] = request.path
        
        return self.create(**data)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")
    
    def get_establishment_stats(self, establishment, days=30):
        """Retorna estatísticas agregadas para um estabelecimento."""
        from django.db.models import Count, Sum
        from datetime import timedelta
        
        since = timezone.now() - timedelta(days=days)
        
        return self.filter(
            establishment=establishment,
            created_at__gte=since,
        ).values("event_type").annotate(
            count=Count("id"),
        ).order_by("-count")
    
    def get_platform_stats(self, days=30):
        """Retorna estatísticas da plataforma."""
        from django.db.models import Count
        from datetime import timedelta
        
        since = timezone.now() - timedelta(days=days)
        
        return {
            "total_events": self.filter(created_at__gte=since).count(),
            "unique_establishments": self.filter(
                created_at__gte=since,
                establishment__isnull=False,
            ).values("establishment").distinct().count(),
            "events_by_type": self.filter(created_at__gte=since).values(
                "event_type"
            ).annotate(count=Count("id")).order_by("-count"),
        }