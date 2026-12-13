# apps/advertising/api/serializers.py
from rest_framework import serializers
from apps.advertising.models import AdBanner, AdCampaign, SponsoredListing


class AdBannerSerializer(serializers.ModelSerializer):
    is_active_now = serializers.BooleanField(read_only=True)
    destination_url = serializers.CharField(read_only=True)
    ctr_display = serializers.SerializerMethodField()
    
    class Meta:
        model = AdBanner
        fields = [
            "id", "slug", "name", "description", "placement",
            "image", "url", "establishment", "category",
            "starts_at", "ends_at", "is_active_now",
            "destination_url", "priority",
            "impressions_count", "clicks_count", "ctr", "ctr_display",
            "pricing_model", "price",
        ]
        read_only_fields = fields
    
    def get_ctr_display(self, obj):
        return f"{obj.ctr:.2f}%"


class AdBannerCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdBanner
        fields = [
            "name", "description", "placement", "image", "url",
            "establishment", "category", "starts_at", "ends_at",
            "target_cities", "target_categories", "target_devices",
            "priority", "max_impressions", "max_clicks", "daily_budget",
            "pricing_model", "price",
        ]


class AdCampaignSerializer(serializers.ModelSerializer):
    banners = AdBannerSerializer(many=True, read_only=True)
    is_active_now = serializers.BooleanField(read_only=True)
    budget_remaining = serializers.SerializerMethodField()
    overall_ctr = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    
    class Meta:
        model = AdCampaign
        fields = [
            "id", "slug", "name", "description", "image",
            "advertiser_name", "advertiser_email", "advertiser_company",
            "starts_at", "ends_at", "total_budget", "daily_budget",
            "spent_amount", "budget_remaining", "status",
            "target_cities", "target_categories", "target_establishments",
            "total_impressions", "total_clicks", "total_conversions", "overall_ctr",
            "banners", "is_active_now",
        ]
        read_only_fields = fields
    
    def get_budget_remaining(self, obj):
        return str(obj.budget_remaining)


class AdCampaignCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdCampaign
        fields = [
            "name", "description", "image",
            "advertiser_name", "advertiser_email", "advertiser_phone",
            "advertiser_company", "advertiser_cnpj",
            "starts_at", "ends_at", "total_budget", "daily_budget",
            "target_cities", "target_categories", "target_establishments",
        ]


class SponsoredListingSerializer(serializers.ModelSerializer):
    is_active_now = serializers.BooleanField(read_only=True)
    ctr_display = serializers.SerializerMethodField()
    
    class Meta:
        model = SponsoredListing
        fields = [
            "id", "establishment", "placement", "starts_at", "ends_at",
            "priority", "badge_text", "badge_color",
            "impressions_count", "clicks_count", "ctr", "ctr_display",
            "is_active_now", "pricing_model", "price",
        ]
        read_only_fields = fields
    
    def get_ctr_display(self, obj):
        return f"{obj.ctr:.2f}%"


class SponsoredListingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SponsoredListing
        fields = [
            "establishment", "placement", "starts_at", "ends_at",
            "priority", "badge_text", "badge_color",
            "max_impressions", "pricing_model", "price",
        ]