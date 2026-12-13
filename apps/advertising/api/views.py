# apps/advertising/api/views.py
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.advertising.models import AdBanner, AdCampaign, SponsoredListing
from apps.advertising.api.serializers import (
    AdBannerSerializer, AdBannerCreateSerializer,
    AdCampaignSerializer, AdCampaignCreateSerializer,
    SponsoredListingSerializer, SponsoredListingCreateSerializer,
)
from apps.establishments.permissions import IsEstablishmentStaff


class AdBannerViewSet(viewsets.ModelViewSet):
    """Banners publicitários"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return AdBannerCreateSerializer
        return AdBannerSerializer
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return eu.establishment.ad_banners.all()
        return AdBanner.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)
    
    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        banner = self.get_object()
        banner.is_active = not banner.is_active
        banner.save(update_fields=["is_active"])
        return Response({"is_active": banner.is_active})


class AdCampaignViewSet(viewsets.ModelViewSet):
    """Campanhas publicitárias (apenas admin da plataforma)"""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return AdCampaignCreateSerializer
        return AdCampaignSerializer
    
    def get_queryset(self):
        return AdCampaign.objects.prefetch_related("banners").all()


class SponsoredListingViewSet(viewsets.ModelViewSet):
    """Estabelecimentos patrocinados"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return SponsoredListingCreateSerializer
        return SponsoredListingSerializer
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return eu.establishment.sponsored_listings.all()
        return SponsoredListing.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)
    
    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        sponsored = self.get_object()
        sponsored.is_active = not sponsored.is_active
        sponsored.save(update_fields=["is_active"])
        return Response({"is_active": sponsored.is_active})


# ==============================================================================
# PÚBLICO - PARA FRONTEND EXIBIR
# ==============================================================================

class PublicAdBannerViewSet(viewsets.ReadOnlyModelViewSet):
    """Banners públicos para frontend"""
    serializer_class = AdBannerSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        from django.utils import timezone
        now = timezone.now()
        
        queryset = AdBanner.objects.filter(
            is_active=True, is_deleted=False, status="published",
            starts_at__lte=now, ends_at__gte=now
        ).select_related("establishment", "category")
        
        # Filtrar por posicionamento
        placement = self.request.query_params.get("placement")
        if placement:
            queryset = queryset.filter(placement=placement)
        
        # Filtrar por cidade (via establishment)
        cidade = self.request.query_params.get("cidade")
        if cidade:
            queryset = queryset.filter(establishment__address_city__slug=cidade)
        
        # Filtrar por categoria
        categoria = self.request.query_params.get("categoria")
        if categoria:
            queryset = queryset.filter(
                Q(category__slug=categoria) | Q(target_categories__slug=categoria)
            )
        
        return queryset.order_by("-priority", "-created_at")


class PublicSponsoredListingViewSet(viewsets.ReadOnlyModelViewSet):
    """Patrocinados públicos"""
    serializer_class = SponsoredListingSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        from django.utils import timezone
        now = timezone.now()
        
        queryset = SponsoredListing.objects.filter(
            is_active=True, is_deleted=False,
            starts_at__lte=now, ends_at__gte=now
        ).select_related("establishment")
        
        placement = self.request.query_params.get("placement")
        if placement:
            queryset = queryset.filter(placement=placement)
        
        return queryset.order_by("-priority", "-starts_at")