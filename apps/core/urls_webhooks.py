"""
URLs de webhooks para integrações externas.
"""
from django.urls import path
from apps.core.webhooks.views import (
    StripeWebhookView,
    MercadoPagoWebhookView,
    AsaasWebhookView,
    WhatsAppWebhookView,
    CloudinaryWebhookView,
)

app_name = "webhooks"

urlpatterns = [
    # Pagamentos
    path("stripe/", StripeWebhookView.as_view(), name="stripe"),
    path("mercadopago/", MercadoPagoWebhookView.as_view(), name="mercadopago"),
    path("asaas/", AsaasWebhookView.as_view(), name="asaas"),
    
    # WhatsApp Business API
    path("whatsapp/", WhatsAppWebhookView.as_view(), name="whatsapp"),
    
    # Cloudinary
    path("cloudinary/", CloudinaryWebhookView.as_view(), name="cloudinary"),
]