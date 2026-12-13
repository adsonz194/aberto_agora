# apps/core/urls_api.py
from django.urls import path, include
from apps.core.api.views import APIRootView, VersionView, ConfigView, CitiesAutocompleteView, CategoriesAutocompleteView
from apps.accounts.api.views import (
    RegisterStoreView, VerifyEmailView, ResendVerificationCodeView,
    AdminLoginView, MerchantLoginView,
    PasswordResetRequestView, PasswordResetConfirmView,
    MerchantProfileView, TermsView,
)
from apps.establishments.api.views import (
    EstablishmentViewSet, BusinessHoursViewSet, BusinessHoursExceptionViewSet,
    EstablishmentImageViewSet,
)
from apps.categories.api.views import CategoryViewSet
from apps.products.api.views import ProductViewSet, ProductAddonViewSet, CartViewSet, CheckoutWhatsAppView
from apps.promotions.api.views import PromotionViewSet
from apps.subscriptions.api.views import PlanListView, CreateSubscriptionView, SubscriptionViewSet, MercadoPagoWebhookView
from apps.advertising.api.views import AdBannerViewSet, SponsoredListingViewSet
from apps.analytics.api.views import AnalyticsEventView, MerchantStatsView
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'estabelecimentos', EstablishmentViewSet, basename='establishment')
router.register(r'horarios', BusinessHoursViewSet, basename='businesshours')
router.register(r'excecoes-horarios', BusinessHoursExceptionViewSet, basename='businessexception')
router.register(r'imagens', EstablishmentImageViewSet, basename='establishmentimage')
router.register(r'categorias', CategoryViewSet, basename='category')
router.register(r'produtos', ProductViewSet, basename='product')
router.register(r'adicionais', ProductAddonViewSet, basename='productaddon')
router.register(r'promocoes', PromotionViewSet, basename='promotion')
router.register(r'assinaturas', SubscriptionViewSet, basename='subscription')
router.register(r'banners', AdBannerViewSet, basename='adbanner')
router.register(r'patrocinados', SponsoredListingViewSet, basename='sponsoredlisting')

app_name = "api_v1"

urlpatterns = [
    # Root & Config
    path("", APIRootView.as_view(), name="root"),
    path("version/", VersionView.as_view(), name="version"),
    path("config/", ConfigView.as_view(), name="config"),
    
    # Autocomplete
    path("cidades/autocomplete/", CitiesAutocompleteView.as_view(), name="cities_autocomplete"),
    path("categorias/autocomplete/", CategoriesAutocompleteView.as_view(), name="categories_autocomplete"),
    
    # Auth
    path("auth/register/store/", RegisterStoreView.as_view(), name="register_store"),
    path("auth/verify-email/", VerifyEmailView.as_view(), name="verify_email"),
    path("auth/resend-code/", ResendVerificationCodeView.as_view(), name="resend_code"),
    path("auth/admin/login/", AdminLoginView.as_view(), name="admin_login"),
    path("auth/merchant/login/", MerchantLoginView.as_view(), name="merchant_login"),
    path("auth/password/reset/", PasswordResetRequestView.as_view(), name="password_reset_request"),
    path("auth/password/reset/confirm/", PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("auth/merchant/profile/", MerchantProfileView.as_view(), name="merchant_profile"),
    path("terms/", TermsView.as_view(), name="terms"),
    
    # Plans & Subscriptions
    path("planos/", PlanListView.as_view(), name="plan_list"),
    path("assinaturas/criar/", CreateSubscriptionView.as_view(), name="create_subscription"),
    
    # Webhooks
    path("webhooks/mercadopago/", MercadoPagoWebhookView.as_view(), name="mercadopago_webhook"),
    
    # Analytics
    path("analytics/event/", AnalyticsEventView.as_view(), name="analytics_event"),
    path("analytics/merchant/stats/", MerchantStatsView.as_view(), name="merchant_stats"),
    
    # Router
    path("", include(router.urls)),
]