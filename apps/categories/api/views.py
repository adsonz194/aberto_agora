# apps/categories/api/views.py
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.categories.models import Category, ProductAttribute, ProductAttributeOption
from apps.categories.api.serializers import (
    CategorySerializer, CategoryCreateSerializer,
    ProductAttributeSerializer, ProductAttributeOptionSerializer,
)
from apps.establishments.permissions import IsEstablishmentStaff


class CategoryViewSet(viewsets.ModelViewSet):
    """Categorias do cardápio do estabelecimento"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return CategoryCreateSerializer
        return CategorySerializer
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return eu.establishment.menu_categories.filter(is_deleted=False).order_by("order", "name")
        return Category.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)
    
    @action(detail=False, methods=["get"])
    def tree(self, request):
        """Retorna árvore de categorias (pai -> filhos)"""
        queryset = self.get_queryset().filter(parent__isnull=True).prefetch_related(
            "children__children__children"
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class ProductAttributeViewSet(viewsets.ModelViewSet):
    """Atributos de produto (Tamanho, Ponto, etc.)"""
    serializer_class = ProductAttributeSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return ProductAttribute.objects.filter(establishment=eu.establishment).prefetch_related("options")
        return ProductAttribute.objects.none()
    
    def perform_create(self, serializer):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        serializer.save(establishment=eu.establishment)


class ProductAttributeOptionViewSet(viewsets.ModelViewSet):
    """Opções de atributo (P, M, G)"""
    serializer_class = ProductAttributeOptionSerializer
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get_queryset(self):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.request.user, is_active=True).first()
        if eu:
            return ProductAttributeOption.objects.filter(attribute__establishment=eu.establishment)
        return ProductAttributeOption.objects.none()
    
    def perform_create(self, serializer):
        attribute_id = self.kwargs.get("attribute_pk")
        from apps.categories.models import ProductAttribute
        attribute = ProductAttribute.objects.filter(id=attribute_id).first()
        if attribute:
            serializer.save(attribute=attribute)