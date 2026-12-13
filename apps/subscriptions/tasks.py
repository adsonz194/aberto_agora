# apps/subscriptions/tasks.py
from celery import shared_task
from django.utils import timezone
from django.conf import settings
from django.db.models import Q
from datetime import timedelta
import logging
import mercadopago

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def check_upcoming_renewals(self):
    """Verifica assinaturas próximas da renovação e envia avisos"""
    from apps.subscriptions.models import Subscription
    from apps.accounts.tasks import send_email_task
    
    now = timezone.now()
    notice_days = getattr(settings, "SUBSCRIPTION_RENEWAL_NOTICE_DAYS", [30, 15, 7, 3, 1])
    
    for days in notice_days:
        target_date = now + timedelta(days=days)
        start = timezone.make_aware(timezone.datetime.combine(target_date, timezone.datetime.min.time()))
        end = start + timedelta(days=1)
        
        subscriptions = Subscription.objects.filter(
            status=Subscription.Status.ACTIVE,
            is_deleted=False,
            auto_renew=True,
            ends_at__gte=start,
            ends_at__lt=end,
        ).select_related("establishment", "plan", "establishment__owner")
        
        for sub in subscriptions:
            # Verificar se já enviou aviso para este período
            if days in (sub.renewal_notices_sent or []):
                continue
            
            # Enviar email
            send_email_task.delay(
                subject=f"Aviso: Sua assinatura renova em {days} dia(s)",
                template="subscription_renewal_notice",
                context={
                    "establishment_name": sub.establishment.name,
                    "plan_name": sub.plan.name,
                    "days": days,
                    "renewal_date": sub.ends_at.strftime("%d/%m/%Y"),
                    "amount": str(sub.calculate_next_payment_amount()),
                    "billing_period": sub.get_billing_period_display(),
                },
                recipient=sub.establishment.owner.email,
            )
            
            # Marcar como enviado
            notices = sub.renewal_notices_sent or []
            notices.append(days)
            sub.renewal_notices_sent = notices
            sub.save(update_fields=["renewal_notices_sent"])
            
            logger.info(f"Renewal notice sent for {sub.establishment.name}: {days} days")


@shared_task(bind=True, max_retries=3)
def process_pending_payments(self):
    """Processa pagamentos pendentes do Mercado Pago"""
    from apps.subscriptions.models import Subscription, Payment
    
    # Buscar subscriptions PENDING com preference_id
    subscriptions = Subscription.objects.filter(
        status=Subscription.Status.PENDING,
        is_deleted=False,
    ).exclude(mp_preapproval_id="").select_related("establishment", "plan")
    
    sdk = mercadopago.SDK(settings.MERCADOPAGO_CLIENT_SECRET)
    
    for sub in subscriptions:
        try:
            # Verificar status da preapproval no MP
            result = sdk.preapproval().get(sub.mp_preapproval_id)
            
            if result["status"] == 200:
                mp_status = result["response"].get("status")
                
                if mp_status == "authorized":
                    # Ativar assinatura
                    sub.status = Subscription.Status.ACTIVE
                    sub.starts_at = timezone.now()
                    
                    from dateutil.relativedelta import relativedelta
                    period_map = {
                        "monthly": relativedelta(months=1),
                        "annual": relativedelta(years=1),
                    }
                    delta = period_map.get(sub.billing_period, relativedelta(months=1))
                    sub.ends_at = sub.starts_at + delta
                    sub.next_billing_date = sub.ends_at
                    sub.amount_paid = sub.plan.get_current_price(sub.billing_period)
                    sub.save()
                    
                    # Ativar establishment
                    if sub.establishment.status == "pending":
                        sub.establishment.status = "active"
                        sub.establishment.is_publicly_visible = True
                        sub.establishment.save(update_fields=["status", "is_publicly_visible"])
                    
                    logger.info(f"Subscription activated: {sub.id}")
                
                elif mp_status == "paused":
                    sub.status = Subscription.Status.PAST_DUE
                    sub.save(update_fields=["status"])
                    
        except Exception as e:
            logger.error(f"Erro ao verificar preapproval {sub.mp_preapproval_id}: {e}")


@shared_task(bind=True, max_retries=3)
def send_renewal_notices(self):
    """Envia avisos de renovação (chamado pelo beat)"""
    check_upcoming_renewals.delay()


@shared_task(bind=True, max_retries=3)
def check_trial_expirations(self):
    """Verifica trials expirando e converte para pago ou cancela"""
    from apps.subscriptions.models import Subscription
    from apps.accounts.tasks import send_email_task
    
    now = timezone.now()
    tomorrow = now + timedelta(days=1)
    
    # Trials expirando amanhã
    trials = Subscription.objects.filter(
        status=Subscription.Status.TRIALING,
        is_deleted=False,
        trial_ends_at__gte=now,
        trial_ends_at__lt=tomorrow,
    ).select_related("establishment", "plan", "establishment__owner")
    
    for sub in trials:
        send_email_task.delay(
            subject="Seu teste grátis termina amanhã!",
            template="trial_ending",
            context={
                "establishment_name": sub.establishment.name,
                "plan_name": sub.plan.name,
                "amount": str(sub.plan.get_current_price(sub.billing_period)),
                "billing_period": sub.get_billing_period_display(),
            },
            recipient=sub.establishment.owner.email,
        )
    
    # Trials expirados (converter para PENDING para cobrança)
    expired = Subscription.objects.filter(
        status=Subscription.Status.TRIALING,
        is_deleted=False,
        trial_ends_at__lt=now,
    ).select_related("establishment", "plan")
    
    for sub in expired:
        sub.status = Subscription.Status.PENDING
        sub.trial_ends_at = None
        
        # Criar preference MP para primeiro pagamento
        import mercadopago
        sdk = mercadopago.SDK(settings.MERCADOPAGO_CLIENT_SECRET)
        
        owner = sub.establishment.owner
        amount = sub.plan.get_current_price(sub.billing_period)
        
        preference_data = {
            "items": [{
                "title": f"Primeiro pagamento - {sub.plan.name}",
                "quantity": 1,
                "unit_price": float(amount),
            }],
            "payer": {"email": owner.email},
            "external_reference": str(sub.id),
        }
        
        result = sdk.preference().create(preference_data)
        if result["status"] == 201:
            sub.mp_preapproval_id = result["response"]["id"]
            sub.save(update_fields=["status", "mp_preapproval_id", "trial_ends_at"])


@shared_task(bind=True, max_retries=3)
def check_failed_payments(self):
    """Verifica pagamentos falhados e aplica regras de suspensão"""
    from apps.subscriptions.models import Subscription, Payment
    from apps.accounts.tasks import send_email_task
    from django.conf import settings
    
    max_failed = getattr(settings, "MAX_FAILED_PAYMENTS_BEFORE_SUSPEND", 3)
    grace_days = getattr(settings, "GRACE_PERIOD_DAYS", 3)
    
    # Subscriptions PAST_DUE
    past_due = Subscription.objects.filter(
        status=Subscription.Status.PAST_DUE,
        is_deleted=False,
    ).select_related("establishment", "plan", "establishment__owner")
    
    for sub in past_due:
        if sub.failed_billing_attempts >= max_failed:
            # Suspender
            sub.status = Subscription.Status.SUSPENDED
            sub.establishment.is_publicly_visible = False
            sub.establishment.status = "suspended"
            sub.establishment.save(update_fields=["is_publicly_visible", "status"])
            sub.save(update_fields=["status"])
            
            send_email_task.delay(
                subject="Assinatura suspensa - Pagamentos falhados",
                template="subscription_suspended",
                context={
                    "establishment_name": sub.establishment.name,
                    "failed_attempts": sub.failed_billing_attempts,
                },
                recipient=sub.establishment.owner.email,
            )
        else:
            # Verificar se está no grace period
            if sub.last_billing_date:
                grace_end = sub.last_billing_date + timedelta(days=grace_days)
                if timezone.now() > grace_end:
                    sub.failed_billing_attempts += 1
                    sub.save(update_fields=["failed_billing_attempts"])
                    
                    send_email_task.delay(
                        subject=f"Pagamento falhou - Tentativa {sub.failed_billing_attempts}/{max_failed}",
                        template="payment_failed",
                        context={
                            "establishment_name": sub.establishment.name,
                            "attempt": sub.failed_billing_attempts,
                            "max_attempts": max_failed,
                            "grace_days": grace_days,
                        },
                        recipient=sub.establishment.owner.email,
                    )