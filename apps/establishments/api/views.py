# apps/establishments/api/views.py
from rest_framework import viewsets, filters, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q

from apps.establishments.models import Establishment, BusinessHours, BusinessHoursException, EstablishmentImage
from apps.establishments.api.serializers import (
    EstablishmentListSerializer, EstablishmentDetailSerializer,
    EstablishmentUpdateSerializer, BusinessHoursUpdateSerializer,
    BusinessHoursExceptionCreateSerializer, EstablishmentImageSerializer,
)
from apps.establishments.permissions import IsEstablishmentOwner, IsEstablishmentStaff


class EstablishmentViewSet(viewsets.ModelViewSet):
    """
    API para estabelecimentos
    GET    /api/v1/estabelecimentos/           - Lista (público)
    GET    /api/v1/estabelecimentos/{slug}/    - Detalhes (público)
    GET    /api/v1/estabelecimentos/minha/     - Meu estabelecimento (merchant)
    PATCH  /api/v1/estabelecimentos/minha/     - Atualizar minha loja (merchant)
    """
    queryset = Establishment.objects.select_related(
        "address_city", "primary_category"
    ).prefetch_related("categories", "images", "business_hours", "promotions")
    lookup_field = "slug"
    
    def get_serializer_class(self):
        if self.action == "list":
            return EstablishmentListSerializer
        if self.action in ["update", "partial_update", "minha"]:
            return EstablishmentUpdateSerializer
        return EstablishmentDetailSerializer
    
    def get_permissions(self):
        if self.action in ["list", "retrieve", "abertos_agora", "destaque", "patrocinados", "busca"]:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEstablishmentOwner()]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtros públicos
        if self.action in ["list", "retrieve"]:
            queryset = queryset.publicly_visible()
            
            # Filtros
            cidade = self.request.query_params.get("cidade")
            if cidade:
                queryset = queryset.filter(address_city__slug=cidade)
            
            categoria = self.request.query_params.get("categoria")
            if categoria:
                queryset = queryset.filter(categories__slug=categoria)
            
            if self.request.query_params.get("aberto") == "1":
                open_ids = [e.pk for e in queryset if e.is_open_now()]
                queryset = queryset.filter(pk__in=open_ids)
            
            if self.request.query_params.get("promocao") == "1":
                queryset = queryset.filter(promotions__isnull=False).distinct()
            
            # Busca
            search = self.request.query_params.get("q")
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) |
                    Q(trade_name__icontains=search) |
                    Q(description__icontains=search) |
                    Q(categories__name__icontains=search)
                ).distinct()
            
            # Ordenação
            ordenar = self.request.query_params.get("ordenar", "relevancia")
            if ordenar == "nome":
                queryset = queryset.order_by("name")
            elif ordenar == "avaliacao":
                queryset = queryset.order_by("-rating", "-reviews_count")
            else:
                queryset = queryset.order_by("-is_sponsored", "-is_featured", "-created_at")
        
        return queryset
    
    @action(detail=False, methods=["get"])
    def abertos_agora(self, request):
        """Estabelecimentos abertos agora"""
        queryset = self.get_queryset().publicly_visible()
        open_ids = [e.pk for e in queryset if e.is_open_now()]
        queryset = queryset.filter(pk__in=open_ids)
        
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def destaque(self, request):
        """Estabelecimentos em destaque"""
        queryset = self.get_queryset().publicly_visible().filter(is_featured=True)
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def patrocinados(self, request):
        """Estabelecimentos patrocinados"""
        from django.utils import timezone
        queryset = self.get_queryset().publicly_visible().filter(
            is_sponsored=True
        ).filter(
            Q(sponsored_until__isnull=True) | Q(sponsored_until__gt=timezone.now())
        )
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated, IsEstablishmentOwner])
    def minha(self, request):
        """Meu estabelecimento"""
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(
            user=request.user, is_active=True
        ).select_related("establishment").first()
        
        if not eu:
            return Response(
                {"error": {"code": "no_establishment", "message": "Nenhum estabelecimento vinculado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = self.get_serializer(eu.establishment)
        return Response(serializer.data)
    
    @minha.mapping.patch
    def minha_update(self, request):
        eu = EstablishmentUser.objects.filter(
            user=request.user, is_active=True
        ).select_related("establishment").first()
        
        if not eu:
            return Response(
                {"error": {"code": "no_establishment", "message": "Nenhum estabelecimento vinculado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = self.get_serializer(eu.establishment, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class BusinessHoursViewSet(viewsets.ModelViewSet):
    """Horários de funcionamento"""
    serializer_class = BusinessHoursUpdateSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return BusinessHours.objects.filter(establishment=eu.establishment)
        return BusinessHours.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)


class BusinessHoursExceptionViewSet(viewsets.ModelViewSet):
    """Exceções de horário (feriados)"""
    serializer_class = BusinessHoursExceptionCreateSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return BusinessHoursException.objects.filter(establishment=eu.establishment)
        return BusinessHoursException.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)


class EstablishmentImageViewSet(viewsets.ModelViewSet):
    """Imagens do estabelecimento"""
    serializer_class = EstablishmentImageSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return EstablishmentImage.objects.filter(establishment=eu.establishment)
        return EstablishmentImage.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)