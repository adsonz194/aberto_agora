# apps/products/api/serializers.py
from rest_framework import serializers
from apps.products.models import Product, ProductImage, ProductAddon, ProductAddonOption, ProductVariant
from apps.categories.api.serializers import CategorySerializer


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "image_type", "title", "order"]
        read_only_fields = ["id", "product", "created_at"]


class ProductAddonOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAddonOption
        fields = ["id", "name", "description", "price", "is_default", "is_available", "order"]
        read_only_fields = ["id", "addon", "created_at"]


class ProductAddonSerializer(serializers.ModelSerializer):
    options = ProductAddonOptionSerializer(many=True, read_only=True)
    
    class Meta:
        model = ProductAddon
        fields = [
            "id", "name", "description", "selection_type",
            "min_selections", "max_selections", "is_required",
            "is_active", "order", "options",
        ]
        read_only_fields = ["id", "establishment", "created_at"]


class ProductVariantSerializer(serializers.ModelSerializer):
    attributes = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductVariant
        fields = [
            "id", "name", "sku", "price", "promotional_price",
            "stock_quantity", "track_stock", "low_stock_threshold",
            "is_active", "attributes",
        ]
        read_only_fields = ["id", "slug", "product", "created_at"]
    
    def get_attributes(self, obj):
        return [{"id": str(a.id), "name": a.name, "option": a.option.name} for a in obj.attributes.all()]


class ProductListSerializer(serializers.ModelSerializer):
    """Leve para listagens"""
    category = serializers.CharField(source="category.name", read_only=True)
    current_price = serializers.SerializerMethodField()
    has_promotion = serializers.BooleanField(read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    main_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            "id", "slug", "name", "short_description", "category",
            "price", "current_price", "promotional_price", "has_promotion",
            "discount_percentage", "is_featured", "is_bestseller", "is_new",
            "is_vegetarian", "is_vegan", "is_gluten_free", "spicy_level",
            "prep_time_min", "prep_time_max", "main_image",
        ]
        read_only_fields = fields
    
    def get_current_price(self, obj):
        return str(obj.current_price)
    
    def get_main_image(self, obj):
        img = obj.images.filter(image_type="main").first() or obj.images.first()
        return img.image.url if img and img.image else None


class ProductDetailSerializer(ProductListSerializer):
    """Completo para detalhes"""
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    addons = ProductAddonSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    promotions = serializers.SerializerMethodField()
    
    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "description", "calories", "protein", "carbs", "fat",
            "allergens", "images", "addons", "variants", "promotions",
        ]
    
    def get_promotions(self, obj):
        from apps.promotions.api.serializers import PromotionSerializer
        promos = obj.promotions.filter(
            is_active=True, is_deleted=False, status="published",
            valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
        )
        return PromotionSerializer(promos, many=True, context=self.context).data


class ProductCreateSerializer(serializers.ModelSerializer):
    images = serializers.ListField(
        child=serializers.ImageField(), write_only=True, required=False
    )
    addons = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False
    )
    
    class Meta:
        model = Product
        fields = [
            "name", "description", "short_description", "category",
            "price", "promotional_price", "promotional_price_valid_until",
            "is_available", "is_featured", "is_bestseller", "is_new",
            "is_vegetarian", "is_vegan", "is_gluten_free", "spicy_level",
            "prep_time_min", "prep_time_max",
            "calories", "protein", "carbs", "fat", "allergens",
            "images", "addons",
        ]
    
    def create(self, validated_data):
        images = validated_data.pop("images", [])
        addons = validated_data.pop("addons", [])
        
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=self.context["request"].user, is_active=True).first()
        product = Product.objects.create(establishment=eu.establishment, **validated_data)
        
        if addons:
            from apps.products.models import ProductAddon
            product.addons.set(ProductAddon.objects.filter(id__in=addons, establishment=eu.establishment))
        
        for i, img in enumerate(images):
            ProductImage.objects.create(
                product=product,
                image=img,
                image_type="main" if i == 0 else "gallery",
                order=i,
            )
        
        return product


class ProductUpdateSerializer(serializers.ModelSerializer):
    images = serializers.ListField(
        child=serializers.ImageField(), write_only=True, required=False
    )
    addons = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False
    )
    delete_images = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False
    )
    
    class Meta:
        model = Product
        fields = [
            "name", "description", "short_description", "category",
            "price", "promotional_price", "promotional_price_valid_until",
            "is_available", "is_featured", "is_bestseller", "is_new",
            "is_vegetarian", "is_vegan", "is_gluten_free", "spicy_level",
            "prep_time_min", "prep_time_max",
            "calories", "protein", "carbs", "fat", "allergens",
            "images", "addons", "delete_images",
        ]
    
    def update(self, instance, validated_data):
        images = validated_data.pop("images", None)
        addons = validated_data.pop("addons", None)
        delete_images = validated_data.pop("delete_images", None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if addons is not None:
            from apps.products.models import ProductAddon
            instance.addons.set(ProductAddon.objects.filter(id__in=addons, establishment=instance.establishment))
        
        if delete_images:
            instance.images.filter(id__in=delete_images).delete()
        
        if images:
            for i, img in enumerate(images):
                ProductImage.objects.create(
                    product=instance,
                    image=img,
                    image_type="gallery",
                    order=instance.images.count() + i,
                )
        
        return instance