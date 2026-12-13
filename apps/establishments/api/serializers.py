# apps/establishments/api/serializers.py
from rest_framework import serializers
from apps.establishments.models import Establishment, BusinessHours, BusinessHoursException, EstablishmentImage
from apps.products.api.serializers import ProductListSerializer


class BusinessHoursSerializer(serializers.ModelSerializer):
    weekday_display = serializers.CharField(source="get_weekday_display", read_only=True)
    
    class Meta:
        model = BusinessHours
        fields = ["weekday", "weekday_display", "opens_at", "closes_at", "is_closed", "opens_at_2", "closes_at_2"]
        read_only_fields = fields


class BusinessHoursExceptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessHoursException
        fields = ["date", "name", "is_closed", "opens_at", "closes_at", "description"]
        read_only_fields = fields


class EstablishmentImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstablishmentImage
        fields = ["id", "image", "image_type", "title", "order"]
        read_only_fields = fields


class EstablishmentListSerializer(serializers.ModelSerializer):
    """Serializer leve para listagens"""
    primary_category = serializers.CharField(source="primary_category.name", read_only=True)
    city = serializers.CharField(source="address_city.name", read_only=True)
    is_open_now = serializers.BooleanField(read_only=True)
    current_status = serializers.CharField(source="get_current_status_display", read_only=True)
    logo_url = serializers.SerializerMethodField()
    cover_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Establishment
        fields = [
            "id", "slug", "name", "trade_name", "primary_category",
            "city", "address_neighborhood", "phone", "whatsapp",
            "is_open_now", "current_status", "is_featured", "is_sponsored",
            "rating", "reviews_count", "logo_url", "cover_url",
            "delivery_fee", "min_order_value", "delivery_time_min", "delivery_time_max",
        ]
        read_only_fields = fields
    
    def get_logo_url(self, obj):
        logo = obj.images.filter(image_type="logo").first()
        return logo.image.url if logo and logo.image else None
    
    def get_cover_url(self, obj):
        cover = obj.images.filter(image_type="cover").first()
        return cover.image.url if cover and cover.image else None


class EstablishmentDetailSerializer(EstablishmentListSerializer):
    """Serializer completo para detalhes"""
    business_hours = BusinessHoursSerializer(many=True, read_only=True)
    exceptions = BusinessHoursExceptionSerializer(many=True, read_only=True)
    categories = serializers.StringRelatedField(many=True)
    full_address = serializers.CharField(read_only=True)
    gallery = serializers.SerializerMethodField()
    menu_categories = serializers.SerializerMethodField()
    promotions = serializers.SerializerMethodField()
    whatsapp_url = serializers.SerializerMethodField()
    
    class Meta(EstablishmentListSerializer.Meta):
        fields = EstablishmentListSerializer.Meta.fields + [
            "description", "email", "website", "instagram", "facebook",
            "address_street", "address_number", "address_complement",
            "address_zipcode", "latitude", "longitude",
            "business_hours", "exceptions", "categories", "full_address",
            "gallery", "menu_categories", "promotions", "whatsapp_url",
            "accepting_orders", "temporarily_closed", "temporary_closure_reason", "temporary_closure_until",
        ]
    
    def get_gallery(self, obj):
        images = obj.images.filter(image_type__in=["gallery", "ambience", "exterior"]).order_by("order")
        return EstablishmentImageSerializer(images, many=True, context=self.context).data
    
    def get_menu_categories(self, obj):
        from apps.categories.models import Category
        categories = obj.menu_categories.filter(is_active=True, is_deleted=False).prefetch_related(
            "products__images", "products__addons"
        ).order_by("order", "name")
        
        result = []
        for cat in categories:
            products = cat.products.filter(is_available=True, is_deleted=False, status="active")
            result.append({
                "id": str(cat.id),
                "name": cat.name,
                "slug": cat.slug,
                "icon": cat.icon,
                "color": cat.color,
                "products": ProductListSerializer(products, many=True, context=self.context).data,
            })
        return result
    
    def get_promotions(self, obj):
        from apps.promotions.models import Promotion
        from apps.promotions.api.serializers import PromotionSerializer
        promotions = obj.promotions.filter(
            is_active=True, is_deleted=False, status="published",
            valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
        ).order_by("-is_featured", "-created_at")
        return PromotionSerializer(promotions, many=True, context=self.context).data
    
    def get_whatsapp_url(self, obj):
        return obj.get_whatsapp_url()


class EstablishmentUpdateSerializer(serializers.ModelSerializer):
    """Para comerciante atualizar sua loja"""
    logo = serializers.ImageField(required=False)
    cover = serializers.ImageField(required=False)
    
    class Meta:
        model = Establishment
        fields = [
            "trade_name", "description", "phone", "whatsapp", "email",
            "website", "instagram", "facebook",
            "address_street", "address_number", "address_complement",
            "address_neighborhood", "address_zipcode",
            "logo", "cover",
            "min_order_value", "delivery_fee", "delivery_time_min", "delivery_time_max",
            "accepting_orders",
        ]
    
    def validate_whatsapp(self, value):
        if value:
            from apps.core.validators import validate_phone_br
            validate_phone_br(value)
        return value


class BusinessHoursUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessHours
        fields = ["weekday", "opens_at", "closes_at", "is_closed", "opens_at_2", "closes_at_2"]


class BusinessHoursExceptionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessHoursException
        fields = ["date", "name", "is_closed", "opens_at", "closes_at", "description"]