"""
URLs principais do app accounts.
"""
from django.urls import path, include
from apps.accounts.views import (
    CustomLoginView,
    CustomSignupView,
    CustomLogoutView,
    profile_view,
    ProfileUpdateView,
    MerchantProfileUpdateView,
    AddressUpdateView,
    sessions_view,
    revoke_session,
    revoke_all_sessions,
    MerchantAccountView,
    MerchantSecurityView,
    CustomPasswordResetView,
    EmailVerificationView,
)

app_name = "accounts"

urlpatterns = [
    # Auth (overriding allauth)
    path("login/", CustomLoginView.as_view(), name="login"),
    path("signup/", CustomSignupView.as_view(), name="signup"),
    path("logout/", CustomLogoutView.as_view(), name="logout"),
    
    # Password reset custom
    path("password/reset/custom/<str:token>/", CustomPasswordResetView.as_view(), name="password_reset_custom"),
    
    # Email verification
    path("email/verify/<str:token>/", EmailVerificationView.as_view(), name="email_verify"),
    
    # Profile
    path("perfil/", profile_view, name="profile"),
    path("perfil/editar/", ProfileUpdateView.as_view(), name="profile_edit"),
    path("perfil/comerciante/", MerchantProfileUpdateView.as_view(), name="merchant_profile"),
    path("perfil/endereco/", AddressUpdateView.as_view(), name="address_edit"),
    
    # Sessions
    path("sessoes/", sessions_view, name="sessions"),
    path("sessoes/<uuid:session_id>/revogar/", revoke_session, name="revoke_session"),
    path("sessoes/revogar-todas/", revoke_all_sessions, name="revoke_all_sessions"),
    
    # Allauth URLs (para 2FA, social, etc.)
    path("", include("allauth.urls")),
    path("2fa/", include("two_factor.urls", namespace="two_factor")),
]