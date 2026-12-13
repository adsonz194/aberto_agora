"""
Managers personalizados para estabelecimentos.
"""
from django.db import models
from django.utils import timezone
from django.db.models import Q, Count, Prefetch
from apps.core.managers import ActiveManager, EstablishmentManager


class EstablishmentManager(EstablishmentManager, ActiveManager):
    """
    Manager para estabelecimentos com queries otimizadas.
    """
    
    def publicly_visible(self):
        """Estabelecimentos visíveis publicamente (com assinatura ativa)."""
        from apps.subscriptions.models import Subscription
        
        return self.filter(
            is_active=True,
            is_publicly_visible=True,
            status="active",
        ).exclude(
            # Excluir sem assinatura ou assinatura inativa
            ~Q(
                subscriptions__status=Subscription.Status.ACTIVE,
                subscriptions__ends_at__gt=timezone.now(),
            )
        ).distinct()
    
    def open_now(self, city=None):
        """Estabelecimentos abertos agora."""
        # Esta query é complexa - melhor usar método Python ou raw SQL
        # Para performance, usar cache + verificação em Python
        establishments = self.publicly_visible()
        if city:
            establishments = establishments.filter(address_city=city)
        
        # Filtrar em Python (pode ser otimizado com PostgreSQL functions)
        open_establishments = []
        for est in establishments.select_related("address_city").prefetch_related(
            "business_hours", "hours_exceptions"
        ):
            if est.is_open_now():
                open_establishments.append(est.pk)
        
        return self.filter(pk__in=open_establishments)
    
    def featured(self):
        """Estabelecimentos em destaque."""
        return self.publicly_visible().filter(is_featured=True)
    
    def sponsored(self):
        """Estabelecimentos patrocinados (com patrocínio válido)."""
        return self.publicly_visible().filter(
            is_sponsored=True,
        ).filter(
            Q(sponsored_until__isnull=True) | Q(sponsored_until__gt=timezone.now())
        )
    
    def by_category(self, category_slug):
        """Estabelecimentos de uma categoria."""
        return self.publicly_visible().filter(
            categories__slug=category_slug,
        )
    
    def by_city(self, city_slug):
        """Estabelecimentos de uma cidade."""
        return self.publicly_visible().filter(
            address_city__slug=city_slug,
        )
    
    def search(self, query):
        """Busca textual."""
        return self.publicly_visible().filter(
            Q(name__icontains=query) |
            Q(trade_name__icontains=query) |
            Q(description__icontains=query) |
            Q(address_street__icontains=query) |
            Q(address_neighborhood__icontains=query)
        )
    
    def with_stats(self):
        """Com estatísticas anotadas."""
        return self.annotate(
            products_count=Count("products", distinct=True),
            promotions_count=Count("promotions", distinct=True),
            menu_categories_count=Count("menu_categories", distinct=True),
        )
    
    def for_user(self, user):
        """Estabelecimentos que o usuário gerencia."""
        from apps.establishments.models import EstablishmentUser
        user_establishments = EstablishmentUser.objects.filter(
            user=user, is_active=True
        ).values_list("establishment_id", flat=True)
        return self.filter(id__in=user_establishments)


class BusinessHoursManager(models.Manager):
    """Manager para horários de funcionamento."""
    
    def for_weekday(self, weekday):
        return self.filter(weekday=weekday, is_active=True)
    
    def current_weekday(self):
        now = timezone.localtime(timezone.now())
        return self.for_weekday(now.weekday())
    
    def open_now(self):
        now = timezone.localtime(timezone.now())
        current_time = now.time()
        
        # Query complexa para horários que estão abertos agora
        return self.filter(
            is_active=True,
            is_closed=False,
        ).filter(
            Q(opens_at__lte=current_time, closes_at__gt=current_time) |
            Q(
                opens_at__gt=models.F("closes_at"),  # Atravessa meia-noite
                # opens_at <= time OR closes_at > time
            )
        )


class EstablishmentImageManager(ActiveManager):
    """Manager para imagens do estabelecimento."""
    
    def by_type(self, image_type):
        return self.filter(image_type=image_type)
    
    def logo(self):
        return self.by_type("logo").first()
    
    def cover(self):
        return self.by_type("cover").first()
    
    def gallery(self):
        return self.by_type("gallery")