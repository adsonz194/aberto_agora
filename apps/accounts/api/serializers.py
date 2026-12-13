# apps/accounts/api/serializers.py (continuação)
from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.accounts.models import User, UserRole
from apps.establishments.models import EstablishmentRegistration
from apps.subscriptions.models import Plan
from django.conf import settings

User = get_user_model()


class RegisterStoreSerializer(serializers.Serializer):
    """Validação completa do registro"""
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=255)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=10)
    password_confirm = serializers.CharField(write_only=True)
    
    store_name = serializers.CharField(max_length=200)
    store_slug = serializers.SlugField(max_length=220)
    
    plan_id = serializers.UUIDField()
    billing_period = serializers.ChoiceField(choices=Plan.BillingPeriod.choices)
    
    terms_accepted = serializers.BooleanField()
    privacy_accepted = serializers.BooleanField()
    auto_renewal_notice = serializers.BooleanField(default=True)
    marketing_consent = serializers.BooleanField(default=False)
    
    logo = serializers.ImageField(required=False)
    
    def validate_password(self, value):
        from apps.core.validators import CustomPasswordValidator
        validator = CustomPasswordValidator()
        validator.validate(value)
        return value
    
    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError("Senhas não conferem.")
        
        # Verificar slug único
        if EstablishmentRegistration.objects.filter(store_slug=attrs["store_slug"], is_deleted=False).exists():
            raise serializers.ValidationError({"store_slug": "Slug já em uso."})
        
        # Verificar plano válido
        plan = Plan.objects.filter(
            id=attrs["plan_id"], 
            is_active=True, 
            is_deleted=False, 
            status="published"
        ).first()
        if not plan:
            raise serializers.ValidationError({"plan_id": "Plano inválido."})
        
        # Validar logo se enviada
        logo = self.initial_data.get("logo")
        if logo:
            if logo.size > settings.STORE_LOGO_MAX_SIZE_MB * 1024 * 1024:
                raise serializers.ValidationError({"logo": f"Máximo {settings.STORE_LOGO_MAX_SIZE_MB}MB."})
            
            # Verificar formato
            if hasattr(logo, 'image'):
                from PIL import Image
                img = Image.open(logo)
                if img.format not in settings.STORE_LOGO_ALLOWED_FORMATS:
                    raise serializers.ValidationError({"logo": "Formato inválido. Use JPEG, PNG ou WebP."})
                if img.width < settings.STORE_LOGO_REQUIRED_DIMENSIONS[0] or img.height < settings.STORE_LOGO_REQUIRED_DIMENSIONS[1]:
                    raise serializers.ValidationError({
                        "logo": f"Mínimo {settings.STORE_LOGO_REQUIRED_DIMENSIONS[0]}x{settings.STORE_LOGO_REQUIRED_DIMENSIONS[1]}px."
                    })
        
        return attrs


class AdminLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class MerchantLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        email = attrs["email"].lower()
        password = attrs["password"]
        
        user = User.objects.filter(email=email, is_active=True, is_deleted=False).first()
        if not user or not user.check_password(password):
            raise serializers.ValidationError("Credenciais inválidas.")
        
        if not user.is_merchant:
            raise serializers.ValidationError("Acesso restrito a comerciantes.")
        
        if not user.is_verified:
            raise serializers.ValidationError("Email não verificado.")
        
        attrs["user"] = user
        return attrs


class VerifyEmailSerializer(serializers.Serializer):
    registration_id = serializers.UUIDField()
    code = serializers.CharField(min_length=6, max_length=6)


class ResendCodeSerializer(serializers.Serializer):
    registration_id = serializers.UUIDField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)
    new_password = serializers.CharField(write_only=True, min_length=10)
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate_new_password(self, value):
        from apps.core.validators import CustomPasswordValidator
        validator = CustomPasswordValidator()
        validator.validate(value)
        return value
    
    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError("Senhas não conferem.")
        return attrs


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "role", "is_verified", "created_at"]
        read_only_fields = fields


class MerchantProfileSerializer(serializers.ModelSerializer):
    establishment = serializers.SerializerMethodField()
    subscription = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "role", "is_verified", 
                  "terms_accepted", "terms_version", "privacy_accepted", 
                  "marketing_consent", "auto_renewal_notice", "establishment", "subscription"]
        read_only_fields = ["id", "email", "role", "is_verified", "created_at"]
    
    def get_establishment(self, obj):
        from apps.establishments.models import EstablishmentUser
        eu = EstablishmentUser.objects.filter(user=obj, is_active=True).select_related("establishment").first()
        if eu:
            return {
                "id": str(eu.establishment.id),
                "slug": eu.establishment.slug,
                "name": eu.establishment.name,
                "status": eu.establishment.status,
            }
        return None
    
    def get_subscription(self, obj):
        from apps.establishments.models import EstablishmentUser
        from apps.subscriptions.models import Subscription
        eu = EstablishmentUser.objects.filter(user=obj, is_active=True).first()
        if eu:
            sub = getattr(eu.establishment, "subscription", None)
            if sub:
                return {
                    "id": str(sub.id),
                    "status": sub.status,
                    "plan": sub.plan.tier,
                    "ends_at": sub.ends_at,
                    "auto_renew": sub.auto_renew,
                }
        return None