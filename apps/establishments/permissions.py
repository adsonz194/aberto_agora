# apps/establishments/permissions.py
from rest_framework import permissions
from apps.establishments.models import EstablishmentUser


class IsEstablishmentStaff(permissions.BasePermission):
    """
    Permite acesso se o usuário está vinculado ao estabelecimento
    e tem permissão adequada.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Superadmin tem acesso total
        if request.user.is_admin:
            return True
        
        # Verificar vínculo com estabelecimento
        eu = EstablishmentUser.objects.filter(
            user=request.user, is_active=True
        ).select_related("establishment").first()
        
        if not eu:
            return False
        
        # Guardar no request para uso posterior
        request.establishment = eu.establishment
        request.establishment_user = eu
        
        return True
    
    def has_object_permission(self, request, view, obj):
        # Verificar se o objeto pertence ao estabelecimento do usuário
        if hasattr(obj, "establishment"):
            return obj.establishment == request.establishment
        if hasattr(obj, "establishment_user"):
            return obj.establishment_user.establishment == request.establishment
        if hasattr(obj, "product") and hasattr(obj.product, "establishment"):
            return obj.product.establishment == request.establishment
        return False


class IsEstablishmentOwner(permissions.BasePermission):
    """Apenas o owner do estabelecimento"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_admin:
            return True
        
        eu = EstablishmentUser.objects.filter(
            user=request.user, is_active=True, role=EstablishmentUser.Role.OWNER
        ).select_related("establishment").first()
        
        if not eu:
            return False
        
        request.establishment = eu.establishment
        request.establishment_user = eu
        return True
    
    def has_object_permission(self, request, view, obj):
        if hasattr(obj, "establishment"):
            return obj.establishment == request.establishment
        return False


class IsEstablishmentManagerOrOwner(permissions.BasePermission):
    """Owner ou Manager"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_admin:
            return True
        
        eu = EstablishmentUser.objects.filter(
            user=request.user, 
            is_active=True, 
            role__in=[EstablishmentUser.Role.OWNER, EstablishmentUser.Role.MANAGER]
        ).select_related("establishment").first()
        
        if not eu:
            return False
        
        request.establishment = eu.establishment
        request.establishment_user = eu
        return True