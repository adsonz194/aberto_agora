# apps/analytics/tasks.py
from celery import shared_task
from django.utils import timezone
from django.db.models import Count, Sum
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def track_whatsapp_click(self, establishment_id, session_key):
    """Registra clique no WhatsApp"""
    try:
        from apps.analytics.models import AnalyticsEvent
        from apps.establishments.models import Establishment
        
        establishment = Establishment.objects.get(id=establishment_id)
        
        AnalyticsEvent.objects.create(
            event_type="whatsapp_click",
            establishment=establishment,
            session_key=session_key or "",
            metadata={"source": "store_page"},
        )
        
        # Incrementar contador no establishment
        Establishment.objects.filter(id=establishment_id).update(
            whatsapp_clicks_count=Establishment.whatsapp_clicks_count + 1
        )
        
    except Exception as e:
        logger.error(f"Erro ao track whatsapp click: {e}")
        raise self.retry(exc=e, countdown=60)


@shared_task(bind=True, max_retries=3)
def track_order_initiated(self, establishment_id, session_key, order_data):
    """Registra pedido iniciado via WhatsApp"""
    try:
        from apps.analytics.models import AnalyticsEvent
        from apps.establishments.models import Establishment
        
        establishment = Establishment.objects.get(id=establishment_id)
        
        AnalyticsEvent.objects.create(
            event_type="whatsapp_order_initiated",
            establishment=establishment,
            session_key=session_key or "",
            metadata=order_data,
        )
        
    except Exception as e:
        logger.error(f"Erro ao track order initiated: {e}")
        raise self.retry(exc=e, countdown=60)


@shared_task
def aggregate_daily_metrics(date=None):
    """Agrega métricas diárias para todos os estabelecimentos"""
    from apps.analytics.models import AnalyticsEvent, DailyMetrics
    from apps.establishments.models import Establishment
    
    if date is None:
        date = timezone.now().date() - timedelta(days=1)  # Ontem
    
    start = timezone.make_aware(timezone.datetime.combine(date, timezone.datetime.min.time()))
    end = start + timedelta(days=1)
    
    establishments = Establishment.objects.filter(is_active=True, is_deleted=False)
    
    for establishment in establishments:
        events = AnalyticsEvent.objects.filter(
            establishment=establishment,
            created_at__gte=start,
            created_at__lt=end,
        )
        
        metrics, _ = DailyMetrics.objects.get_or_create(
            establishment=establishment,
            date=date,
        )
        
        event_counts = events.values("event_type").annotate(count=Count("id"))
        event_map = {item["event_type"]: item["count"] for item in event_counts}
        
        metrics.page_views = event_map.get("page_view", 0)
        metrics.store_views = event_map.get("store_view", 0)
        metrics.menu_views = event_map.get("menu_view", 0)
        metrics.product_views = event_map.get("product_view", 0)
        metrics.promotion_views = event_map.get("promotion_view", 0)
        metrics.whatsapp_clicks = event_map.get("whatsapp_click", 0)
        metrics.whatsapp_orders = event_map.get("whatsapp_order_initiated", 0)
        metrics.search_appearances = event_map.get("search", 0)
        metrics.search_clicks = event_map.get("search_result_click", 0)
        metrics.ad_impressions = event_map.get("ad_impression", 0)
        metrics.ad_clicks = event_map.get("ad_click", 0)
        
        # Visitantes únicos
        metrics.unique_sessions = events.values("session_key").distinct().count()
        metrics.unique_visitors = events.exclude(user__isnull=True).values("user").distinct().count()
        
        # Top produtos
        product_views = events.filter(event_type="product_view").values(
            "metadata__product_id", "metadata__product_name"
        ).annotate(count=Count("id")).order_by("-count")[:10]
        
        metrics.top_products = list(product_views)
        
        metrics.save()
    
    logger.info(f"Daily metrics aggregated for {date}")


@shared_task
def aggregate_platform_metrics(date=None):
    """Agrega métricas da plataforma"""
    from apps.analytics.models import PlatformMetrics, AnalyticsEvent
    from apps.establishments.models import Establishment
    from apps.subscriptions.models import Subscription, Payment
    
    if date is None:
        date = timezone.now().date() - timedelta(days=1)
    
    start = timezone.make_aware(timezone.datetime.combine(date, timezone.datetime.min.time()))
    end = start + timedelta(days=1)
    
    metrics, _ = PlatformMetrics.objects.get_or_create(date=date)
    
    # Estabelecimentos
    metrics.total_establishments = Establishment.objects.filter(is_deleted=False).count()
    metrics.active_establishments = Establishment.objects.filter(is_active=True, is_deleted=False).count()
    metrics.new_establishments = Establishment.objects.filter(
        created_at__gte=start, created_at__lt=end, is_deleted=False
    ).count()
    
    # Assinaturas
    metrics.active_subscriptions = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE, is_deleted=False
    ).count()
    metrics.new_subscriptions = Subscription.objects.filter(
        created_at__gte=start, created_at__lt=end, is_deleted=False
    ).count()
    metrics.cancelled_subscriptions = Subscription.objects.filter(
        cancelled_at__gte=start, cancelled_at__lt=end, is_deleted=False
    ).count()
    metrics.expired_subscriptions = Subscription.objects.filter(
        status=Subscription.Status.EXPIRED, ends_at__gte=start, ends_at__lt=end, is_deleted=False
    ).count()
    
    # MRR
    active_subs = Subscription.objects.filter(status=Subscription.Status.ACTIVE, is_deleted=False)
    metrics.mrr = active_subs.aggregate(total=Sum("amount_paid"))["total"] or 0
    
    # Pagamentos
    metrics.successful_payments = Payment.objects.filter(
        status=Payment.Status.COMPLETED, paid_at__gte=start, paid_at__lt=end
    ).count()
    metrics.failed_payments = Payment.objects.filter(
        status=Payment.Status.FAILED, failed_at__gte=start, failed_at__lt=end
    ).count()
    metrics.revenue = Payment.objects.filter(
        status=Payment.Status.COMPLETED, paid_at__gte=start, paid_at__lt=end
    ).aggregate(total=Sum("amount"))["total"] or 0
    
    # Tráfego
    events = AnalyticsEvent.objects.filter(created_at__gte=start, created_at__lt=end)
    metrics.total_visits = events.count()
    metrics.unique_visitors = events.exclude(user__isnull=True).values("user").distinct().count()
    metrics.whatsapp_clicks = events.filter(event_type="whatsapp_click").count()
    
    # Publicidade
    from apps.advertising.models import AdCampaign
    metrics.active_campaigns = AdCampaign.objects.filter(status=AdCampaign.Status.ACTIVE).count()
    
    metrics.save()
    
    logger.info(f"Platform metrics aggregated for {date}")


@shared_task
def generate_establishment_report(establishment_id, period_start, period_end, report_type, generated_by_id):
    """Gera relatório para estabelecimento"""
    from apps.analytics.models import Report, DailyMetrics
    from apps.establishments.models import Establishment
    from django.contrib.auth import get_user_model
    import csv
    import io
    
    User = get_user_model()
    
    try:
        establishment = Establishment.objects.get(id=establishment_id)
        generated_by = User.objects.get(id=generated_by_id) if generated_by_id else None
        
        report = Report.objects.create(
            report_type=report_type,
            establishment=establishment,
            generated_by=generated_by,
            period_start=period_start,
            period_end=period_end,
            status=Report.Status.GENERATING,
        )
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        writer.writerow([
            "Data", "Visualizações Página", "Visualizações Loja", "Visualizações Cardápio",
            "Visualizações Produtos", "Visualizações Promoções", "Cliques WhatsApp",
            "Pedidos WhatsApp", "Aparições Busca", "Cliques Busca", "Impressões Anúncios",
            "Cliques Anúncios", "Visitantes Únicos", "Sessões Únicas"
        ])
        
        metrics = DailyMetrics.objects.filter(
            establishment=establishment,
            date__gte=period_start,
            date__lte=period_end,
        ).order_by("date")
        
        for m in metrics:
            writer.writerow([
                m.date, m.page_views, m.store_views, m.menu_views,
                m.product_views, m.promotion_views, m.whatsapp_clicks,
                m.whatsapp_orders, m.search_appearances, m.search_clicks,
                m.ad_impressions, m.ad_clicks, m.unique_visitors, m.unique_sessions
            ])
        
        from django.core.files.base import ContentFile
        csv_content = output.getvalue()
        report.file.save(
            f"report_{establishment.slug}_{period_start}_{period_end}.csv",
            ContentFile(csv_content.encode("utf-8")),
        )
        report.file_size = len(csv_content.encode("utf-8"))
        report.status = Report.Status.COMPLETED
        report.completed_at = timezone.now()
        report.save()
        
        logger.info(f"Report generated for {establishment.name}: {report.id}")
        
    except Exception as e:
        logger.error(f"Failed to generate report: {e}")
        if 'report' in locals():
            report.status = Report.Status.FAILED
            report.error_message = str(e)
            report.save()
        raise


@shared_task
def cleanup_old_analytics_data():
    """Limpa dados antigos (LGPD)"""
    from apps.analytics.models import AnalyticsEvent, AuditLog
    from django.conf import settings
    
    retention_days = getattr(settings, "DATA_RETENTION_DAYS", 2555)
    cutoff = timezone.now() - timedelta(days=retention_days)
    
    deleted_events, _ = AnalyticsEvent.objects.filter(created_at__lt=cutoff).delete()
    deleted_audit, _ = AuditLog.objects.filter(created_at__lt=cutoff).delete()
    
    logger.info(f"Cleaned up {deleted_events} analytics events and {deleted_audit} audit logs older than {retention_days} days")