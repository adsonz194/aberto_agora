"""
Views de webhooks para integrações externas.
"""
import json
import logging
import hmac
import hashlib
from django.http import HttpResponse, HttpResponseBadRequest
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.conf import settings

logger = logging.getLogger(__name__)


@method_decorator(csrf_exempt, name="dispatch")
class BaseWebhookView(View):
    """
    Base class para webhooks.
    """
    def verify_signature(self, payload, signature, secret):
        """Verifica assinatura HMAC."""
        expected = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)
    
    def post(self, request, *args, **kwargs):
        return HttpResponseBadRequest("Not implemented")


@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookView(BaseWebhookView):
    """
    Webhook do Stripe.
    """
    def post(self, request, *args, **kwargs):
        if not settings.ENABLE_PAYMENT_INTEGRATION:
            return HttpResponseBadRequest("Payment integration disabled")
        
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")
        
        if not sig_header:
            logger.warning("Stripe webhook missing signature")
            return HttpResponseBadRequest("Missing signature")
        
        # Verificar assinatura
        # import stripe
        # try:
        #     event = stripe.Webhook.construct_event(
        #         payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        #     )
        # except ValueError:
        #     return HttpResponseBadRequest("Invalid payload")
        # except stripe.error.SignatureVerificationError:
        #     return HttpResponseBadRequest("Invalid signature")
        
        # Processar evento
        # event_type = event["type"]
        # data = event["data"]["object"]
        
        logger.info(f"Stripe webhook received: {sig_header[:20]}...")
        return HttpResponse(status=200)


@method_decorator(csrf_exempt, name="dispatch")
class MercadoPagoWebhookView(BaseWebhookView):
    """
    Webhook do Mercado Pago.
    """
    def post(self, request, *args, **kwargs):
        if not settings.ENABLE_PAYMENT_INTEGRATION:
            return HttpResponseBadRequest("Payment integration disabled")
        
        # Mercado Pago envia notification ID, precisamos consultar a API
        notification_id = request.GET.get("id") or request.POST.get("id")
        topic = request.GET.get("topic") or request.POST.get("topic")
        
        logger.info(f"Mercado Pago webhook: topic={topic}, id={notification_id}")
        
        # TODO: Implementar consulta à API do Mercado Pago
        # e processamento do pagamento/assinatura
        
        return HttpResponse(status=200)


@method_decorator(csrf_exempt, name="dispatch")
class AsaasWebhookView(BaseWebhookView):
    """
    Webhook do Asaas.
    """
    def post(self, request, *args, **kwargs):
        if not settings.ENABLE_PAYMENT_INTEGRATION:
            return HttpResponseBadRequest("Payment integration disabled")
        
        # Verificar assinatura Asaas
        signature = request.META.get("HTTP_ASAAS_SIGNATURE")
        payload = request.body
        
        if signature and settings.ASAAS_WEBHOOK_SECRET:
            if not self.verify_signature(payload, signature, settings.ASAAS_WEBHOOK_SECRET):
                logger.warning("Asaas webhook invalid signature")
                return HttpResponseBadRequest("Invalid signature")
        
        try:
            event = json.loads(payload)
            event_type = event.get("event")
            
            logger.info(f"Asaas webhook: {event_type}")
            
            # TODO: Processar eventos (PAYMENT_RECEIVED, PAYMENT_OVERDUE, etc.)
            
        except json.JSONDecodeError:
            return HttpResponseBadRequest("Invalid JSON")
        
        return HttpResponse(status=200)


@method_decorator(csrf_exempt, name="dispatch")
class WhatsAppWebhookView(BaseWebhookView):
    """
    Webhook do WhatsApp Business API.
    """
    def get(self, request, *args, **kwargs):
        # Verificação do webhook (challenge)
        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge")
        
        if mode == "subscribe" and token == settings.WHATSAPP_VERIFY_TOKEN:
            return HttpResponse(challenge)
        
        return HttpResponseBadRequest("Verification failed")
    
    def post(self, request, *args, **kwargs):
        if not settings.ENABLE_WHATSAPP_API:
            return HttpResponseBadRequest("WhatsApp API disabled")
        
        # Verificar assinatura
        signature = request.META.get("HTTP_X_HUB_SIGNATURE_256")
        payload = request.body
        
        if signature and settings.WHATSAPP_API_TOKEN:
            # Formato: sha256=<hash>
            if signature.startswith("sha256="):
                sig_hash = signature[7:]
                if not self.verify_signature(payload, sig_hash, settings.WHATSAPP_API_TOKEN):
                    logger.warning("WhatsApp webhook invalid signature")
                    return HttpResponseBadRequest("Invalid signature")
        
        try:
            data = json.loads(payload)
            logger.info(f"WhatsApp webhook received: {json.dumps(data)[:200]}")
            
            # TODO: Processar mensagens recebidas, status de entrega, etc.
            
        except json.JSONDecodeError:
            return HttpResponseBadRequest("Invalid JSON")
        
        return HttpResponse(status=200)


@method_decorator(csrf_exempt, name="dispatch")
class CloudinaryWebhookView(BaseWebhookView):
    """
    Webhook do Cloudinary para notificações de upload/transformação.
    """
    def post(self, request, *args, **kwargs):
        # Verificar assinatura Cloudinary
        signature = request.META.get("HTTP_X_CLOUDINARY_SIGNATURE")
        payload = request.body
        
        if signature and settings.CLOUDINARY_API_SECRET:
            # Cloudinary usa timestamp + payload
            # Implementar verificação conforme documentação
            pass
        
        try:
            data = json.loads(payload)
            event_type = data.get("event_type") or data.get("event")
            
            logger.info(f"Cloudinary webhook: {event_type}")
            
            # TODO: Processar eventos (upload, delete, transform, etc.)
            
        except json.JSONDecodeError:
            return HttpResponseBadRequest("Invalid JSON")
        
        return HttpResponse(status=200)