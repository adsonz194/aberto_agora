# apps/promotions/api/serializers.py
from rest_framework import serializers
from apps.promotions.models import Promotion, Coupon
from apps.products.api.serializers import ProductListSerializer


class PromotionSerializer(serializers.ModelSerializer):
    products = ProductListSerializer(many=True, read_only=True)
    is_currently_valid = serializers.BooleanField(read_only=True)
    discount_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Promotion
        fields = [
            "id", "slug", "name", "short_description", "description",
            "promo_type", "scope", "discount_percentage", "discount_amount",
            "buy_quantity", "get_quantity", "get_discount_percentage",
            "min_order_value", "products", "categories",
            "valid_from", "valid_until",
            "time_restriction_enabled", "time_restriction_start", "time_restriction_end",
            "time_restriction_weekdays",
            "max_uses_total", "max_uses_per_customer", "uses_count",
            "promo_code", "is_code_required",
            "is_featured", "badge_text", "badge_color",
            "is_currently_valid", "discount_display",
        ]
        read_only_fields = fields
    
    def get_discount_display(self, obj):
        if obj.promo_type == "percentage":
            return f"{obj.discount_percentage}% OFF"
        elif obj.promo_type == "fixed_amount":
            return f"R$ {obj.discount_amount:.2f} OFF"
        elif obj.promo_type == "buy_x_get_y":
            return f"Compre {obj.buy_quantity} Leve {obj.get_quantity} ({obj.get_discount_percentage}% OFF)"
        elif obj.promo_type == "free_delivery":
            return "Frete Grátis"
        return obj.get_promo_type_display()


class PromotionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Promotion
        fields = [
            "name", "description", "short_description",
            "promo_type", "scope",
            "discount_percentage", "discount_amount",
            "buy_quantity", "get_quantity", "get_discount_percentage",
            "min_order_value",
            "products", "categories",
            "valid_from", "valid_until",
            "time_restriction_enabled", "time_restriction_start", "time_restriction_end",
            "time_restriction_weekdays",
            "max_uses_total", "max_uses_per_customer",
            "promo_code", "is_code_required",
            "is_featured", "badge_text", "badge_color",
            "combine_with_other_promos", "requires_authentication",
        ]
    
    def validate(self, attrs):
        # Validações por tipo
        promo_type = attrs.get("promo_type")
        
        if promo_type == "percentage":
            if not attrs.get("discount_percentage"):
                raise serializers.ValidationError({"discount_percentage": "Obrigatório para desconto percentual."})
            if attrs["discount_percentage"] > 100:
                raise serializers.ValidationError({"discount_percentage": "Máximo 100%."})
        
        elif promo_type == "fixed_amount":
            if not attrs.get("discount_amount"):
                raise serializers.ValidationError({"discount_amount": "Obrigatório para desconto fixo."})
        
        elif promo_type == "buy_x_get_y":
            if not attrs.get("buy_quantity") or not attrs.get("get_quantity"):
                raise serializers.ValidationError("buy_quantity e get_quantity obrigatórios.")
        
        # Validação de escopo
        scope = attrs.get("scope")
        if scope == "products" and not attrs.get("products"):
            raise serializers.ValidationError({"products": "Obrigatório para escopo 'produtos'."})
        if scope == "categories" and not attrs.get("categories"):
            raise serializers.ValidationError({"categories": "Obrigatório para escopo 'categorias'."})
        
        # Código único
        if attrs.get("promo_code"):
            from apps.promotions.models import Promotion
            if Promotion.objects.filter(promo_code=attrs["promo_code"]).exclude(
                id=self.instance.id if self.instance else None
            ).exists():
                raise serializers.ValidationError({"promo_code": "Código já em uso."})
        
        return attrs


class CouponSerializer(serializers.ModelSerializer):
    is_valid = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Coupon
        fields = [
            "id", "code", "name", "description",
            "coupon_type", "discount_percentage", "discount_amount", "max_discount_amount",
            "min_order_value",
            "valid_from", "valid_until",
            "max_uses", "max_uses_per_customer", "uses_count",
            "is_active", "is_public", "first_order_only",
            "applicable_products", "applicable_categories",
            "is_valid",
        ]
        read_only_fields = ["id", "code", "uses_count", "is_valid"]


class CouponCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = [
            "code", "name", "description",
            "coupon_type", "discount_percentage", "discount_amount", "max_discount_amount",
            "min_order_value",
            "valid_from", "valid_until",
            "max_uses", "max_uses_per_customer",
            "is_active", "is_public", "first_order_only",
            "applicable_products", "applicable_categories",
        ]
    
    def validate_code(self, value):
        value = value.upper().strip()
        if Coupon.objects.filter(code=value).exists():
            raise serializers.ValidationError("Código já em uso.")
        return value
    
    def validate(self, attrs):
        coupon_type = attrs.get("coupon_type")
        
        if coupon_type == "percentage":
            if not attrs.get("discount_percentage"):
                raise serializers.ValidationError({"discount_percentage": "Obrigatório."})
            if attrs["discount_percentage"] > 100:
                raise serializers.ValidationError({"discount_percentage": "Máximo 100%."})
        
        elif coupon_type == "fixed":
            if not attrs.get("discount_amount"):
                raise serializers.ValidationError({"discount_amount": "Obrigatório."})
        
        return attrs