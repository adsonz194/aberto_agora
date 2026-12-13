"""
URLs do painel do comerciante - Conta e configurações.
"""
from django.urls import path
from apps.accounts.views import MerchantAccountView, MerchantSecurityView

app_name = "merchant_account"

urlpatterns = [
    path("configuracoes/", MerchantAccountView.as_view(), name="settings"),
    path("seguranca/", MerchantSecurityView.as_view(), name="security"),
]