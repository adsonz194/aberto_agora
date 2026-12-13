# apps/promotions/api/views.py
from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from apps.promotions.models import Promotion, Coupon
from apps.promotions.api.serializers import (
    PromotionSerializer, PromotionCreateSerializer,
    CouponSerializer, CouponCreateSerializer,
)
from apps.establishments.permissions import IsEstablishmentStaff


class PromotionViewSet(viewsets.ModelViewSet):
    """Promoções do estabelecimento"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return PromotionCreateSerializer
        return PromotionSerializer
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return eu.establishment.promotions.filter(is_deleted=False).order_by("-created_at")
        return Promotion.objects.none()
    
    def get_permissions(self):
        if self.action in ["list", "retrieve", "validas"]:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEstablishmentStaff()]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        if self.action in ["list", "retrieve"]:
            # Apenas promoções publicadas e válidas
            from django.utils import timezone
            queryset = queryset.filter(
                is_active=True, is_deleted=False, status="published",
                valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
            )
            
            # Filtro por estabelecimento (para público)
            estabelecimento_slug = self.request.query_params.get("estabelecimento")
            if estabelecimento_slug:
                queryset = queryset.filter(establishment__slug=estabelecimento_slug)
        
        return queryset
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)
    
    @action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def validas(self, request):
        """Promoções válidas agora"""
        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        promo = self.get_object()
        promo.status = "published"
        promo.save(update_fields=["status"])
        return Response({"message": "Promoção ativada."})
    
    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        promo = self.get_object()
        promo.is_active = False
        promo.save(update_fields=["is_active"])
        return Response({"message": "Promoção pausada."})


class CouponViewSet(viewsets.ModelViewSet):
    """Cupons de desconto"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return CouponCreateSerializer
        return CouponSerializer
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return eu.establishment.coupons.filter(is_deleted=False).order_by("-created_at")
        return Coupon.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)
    
    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        coupon = self.get_object()
        coupon.is_active = not coupon.is_active
        coupon.save(update_fields=["is_active"])
        return Response({"is_active": coupon.is_active})
    
    @action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def validate(self, request):
        """Valida cupom (público)"""
        code = request.query_params.get("code", "").upper().strip()
        establishment_slug = request.query_params.get("estabelecimento")
        
        if not code or not establishment_slug:
            return Response(
                {"error": {"code": "missing_params", "message": "code e estabelecimento obrigatórios."}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.establishments.models import Establishment
        establishment = Establishment.objects.filter(slug=establishment_slug).first()
        if not establishment:
            return Response(
                {"error": {"code": "not_found", "message": "Estabelecimento não encontrado."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        coupon = Coupon.objects.filter(
            establishment=establishment,
            code=code,
            is_active=True,
            is_deleted=False
        ).first()
        
        if not coupon:
            return Response(
                {"valid": False, "message": "Cupom inválido."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if not coupon.is_valid:
            return Response(
                {"valid": False, "message": "Cupom expirado ou esgotado."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar valor mínimo do carrinho (se enviado)
        subtotal = request.query_params.get("subtotal")
        if subtotal:
            from decimal import Decimal
            if Decimal(subtotal) < coupon.min_order_value:
                return Response(
                    {"valid": False, "message": f"Valor mínimo: R$ {coupon.min_order_value:.2f}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        serializer = CouponSerializer(coupon)
        return Response({"valid": True, "coupon": serializer.data})