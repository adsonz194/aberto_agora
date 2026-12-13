# apps/categories/api/serializers.py
from rest_framework import serializers
from apps.categories.models import Category, ProductAttribute, ProductAttributeOption


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    products_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = [
            "id", "name", "slug", "description", "icon", "color",
            "parent", "order", "show_in_menu", "is_featured",
            "is_active", "children", "products_count",
            "meta_title", "meta_description",
        ]
        read_only_fields = ["id", "slug", "establishment", "created_at", "updated_at"]
    
    def get_children(self, obj):
        children = obj.children.filter(is_active=True, is_deleted=False).order_by("order", "name")
        return CategorySerializer(children, many=True, context=self.context).data
    
    def get_products_count(self, obj):
        return obj.get_products_count()


class CategoryCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "name", "description", "icon", "color",
            "parent", "order", "show_in_menu", "is_featured",
            "is_active", "meta_title", "meta_description",
        ]
    
    def validate_parent(self, value):
        if value and value.establishment != self.context["request"].user.establishment:
            raise serializers.ValidationError("Categoria pai inválida.")
        return value


class ProductAttributeSerializer(serializers.ModelSerializer):
    options = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductAttribute
        fields = [
            "id", "name", "slug", "description", "input_type",
            "is_required", "is_variant", "order", "options",
        ]
        read_only_fields = ["id", "slug", "establishment", "created_at", "updated_at"]
    
    def get_options(self, obj):
        options = obj.options.all().order_by("order")
        return ProductAttributeOptionSerializer(options, many=True).data


class ProductAttributeCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttribute
        fields = [
            "name", "description", "input_type",
            "is_required", "is_variant", "order",
        ]


class ProductAttributeOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttributeOption
        fields = [
            "id", "name", "slug", "color", "price_adjustment",
            "is_default", "order",
        ]
        read_only_fields = ["id", "slug", "attribute", "created_at", "updated_at"]


class ProductAttributeOptionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttributeOption
        fields = [
            "name", "color", "price_adjustment",
            "is_default", "order",
        ]