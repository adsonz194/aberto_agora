# apps/subscriptions/api/serializers.py
from rest_framework import serializers
from apps.subscriptions.models import Plan, Subscription, Payment
from apps.establishments.models import Establishment


class PlanSerializer(serializers.ModelSerializer):
    current_price_monthly = serializers.SerializerMethodField()
    current_price_annual = serializers.SerializerMethodField()
    is_promo_active = serializers.SerializerMethodField()
    
    class Meta:
        model = Plan
        fields = [
            "id", "name", "tier", "description", "features",
            "price_monthly", "price_annual",
            "current_price_monthly", "current_price_annual",
            "promo_price_monthly", "promo_price_annual",
            "promo_valid_until", "is_promo_active",
            "max_products", "max_categories", "max_images",
            "is_featured_homepage", "is_featured_category",
            "includes_analytics", "includes_priority_support",
            "is_popular", "display_order",
        ]
        read_only_fields = fields
    
    def get_current_price_monthly(self, obj):
        return str(obj.get_current_price("monthly"))
    
    def get_current_price_annual(self, obj):
        return str(obj.get_current_price("annual"))
    
    def get_is_promo_active(self, obj):
        from django.utils import timezone
        return bool(
            obj.promo_price_monthly and 
            obj.promo_valid_until and 
            obj.promo_valid_until > timezone.now()
        )


class SubscriptionSerializer(serializers.ModelSerializer):
    plan = PlanSerializer(read_only=True)
    next_payment_amount = serializers.SerializerMethodField()
    days_until_renewal = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Subscription
        fields = [
            "id", "plan", "status", "billing_period",
            "starts_at", "ends_at", "trial_ends_at",
            "amount_paid", "currency",
            "auto_renew", "cancelled_at", "cancellation_reason",
            "next_payment_amount", "days_until_renewal", "is_active",
            "renewal_notices_sent",
        ]
        read_only_fields = fields
    
    def get_next_payment_amount(self, obj):
        return str(obj.calculate_next_payment_amount())
    
    def get_days_until_renewal(self, obj):
        return obj.days_until_renewal


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id", "mp_payment_id", "status", "amount", "currency",
            "net_amount", "fee_amount", "payer_email", "payment_method",
            "installments", "approved_at", "paid_at", "created_at",
        ]
        read_only_fields = fields


class CreateSubscriptionSerializer(serializers.Serializer):
    plan_id = serializers.UUIDField()
    billing_period = serializers.ChoiceField(choices=Plan.BillingPeriod.choices)
    
    def validate_plan_id(self, value):
        from apps.subscriptions.models import Plan
        plan = Plan.objects.filter(
            id=value, is_active=True, is_deleted=False, status="published"
        ).first()
        if not plan:
            raise serializers.ValidationError("Plano inválido.")
        return value