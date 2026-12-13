# apps/analytics/api/views.py
from rest_framework import views, permissions, status
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Count, Sum, Avg
from datetime import timedelta

from apps.analytics.models import AnalyticsEvent, DailyMetrics
from apps.establishments.permissions import IsEstablishmentStaff


class AnalyticsEventView(views.APIView):
    """Registrar evento de analytics (público com rate limit)"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        # Rate limiting simples por sessão
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        # Verificar limite (máx 100 eventos/min por sessão)
        from django.core.cache import cache
        cache_key = f"analytics_rate_{session_key}"
        current = cache.get(cache_key, 0)
        if current >= 100:
            return Response(
                {"error": {"code": "rate_limit", "message": "Muitos eventos."}},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        cache.set(cache_key, current + 1, 60)
        
        # Validar evento
        event_type = request.data.get("event_type")
        if not event_type:
            return Response(
                {"error": {"code": "missing_event_type", "message": "event_type obrigatório."}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Estabelecimento (opcional)
        establishment = None
        establishment_slug = request.data.get("establishment_slug")
        if establishment_slug:
            from apps.establishments.models import Establishment
            establishment = Establishment.objects.filter(slug=establishment_slug).first()
        
        # Criar evento
        AnalyticsEvent.objects.create(
            event_type=event_type,
            establishment=establishment,
            user=request.user if request.user.is_authenticated else None,
            session_key=session_key,
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            referrer=request.META.get("HTTP_REFERER", ""),
            url=request.data.get("url", ""),
            metadata=request.data.get("metadata", {}),
        )
        
        return Response({"success": True})
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")


class MerchantStatsView(views.APIView):
    """Estatísticas do comerciante (merchant)"""
    permission_classes = [permissions.IsAuthenticated, IsEstablishmentStaff]
    
    def get(self, request):
        from apps.establishments.models import EstablishmentUser
        from apps.products.models import Product
        from apps.promotions.models import Promotion
        from apps.subscriptions.models import Subscription, Payment
        from apps.advertising.models import AdBanner, SponsoredListing
        from django.db.models import Count, Sum
        
        eu = EstablishmentUser.objects.filter(user=request.user, is_active=True).first()
        if not eu:
            return Response(
                {"error": {"code": "no_establishment", "message": "Nenhum estabelecimento."}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        establishment = eu.establishment
        now = timezone.now()
        today = now.date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # Métricas do dia (DailyMetrics)
        today_metrics = DailyMetrics.objects.filter(
            establishment=establishment, date=today
        ).first()
        
        week_metrics = DailyMetrics.objects.filter(
            establishment=establishment, date__gte=week_ago
        ).aggregate(
            total_views=Sum("page_views"),
            total_store_views=Sum("store_views"),
            total_whatsapp=Sum("whatsapp_clicks"),
            total_orders=Sum("whatsapp_orders"),
            avg_visitors=Avg("unique_visitors"),
        )
        
        month_metrics = DailyMetrics.objects.filter(
            establishment=establishment, date__gte=month_ago
        ).aggregate(
            total_views=Sum("page_views"),
            total_whatsapp=Sum("whatsapp_clicks"),
            total_orders=Sum("whatsapp_orders"),
        )
        
        # Produtos
        products_stats = {
            "total": Product.objects.filter(establishment=establishment, is_deleted=False).count(),
            "active": Product.objects.filter(establishment=establishment, is_available=True, is_deleted=False).count(),
            "featured": Product.objects.filter(establishment=establishment, is_featured=True, is_deleted=False).count(),
            "out_of_stock": Product.objects.filter(
                establishment=establishment, 
                variants__track_stock=True, 
                variants__stock_quantity=0
            ).distinct().count(),
        }
        
        # Promoções
        promos_stats = {
            "total": Promotion.objects.filter(establishment=establishment, is_deleted=False).count(),
            "active": Promotion.objects.filter(
                establishment=establishment, is_active=True, is_deleted=False,
                status="published"
            ).count(),
        }
        
        # Assinatura
        subscription = getattr(establishment, "subscription", None)
        sub_data = None
        if subscription:
            sub_data = {
                "id": str(subscription.id),
                "status": subscription.status,
                "plan": subscription.plan.tier,
                "ends_at": subscription.ends_at,
                "auto_renew": subscription.auto_renew,
                "days_until_renewal": subscription.days_until_renewal,
                "next_payment": str(subscription.calculate_next_payment_amount()),
            }
        
            # Próximos pagamentos
            next_payments = Payment.objects.filter(
                subscription=subscription, status=Payment.Status.PENDING
            ).order_by("created_at")[:5]
            
            sub_data["next_payments"] = [
                {
                    "id": str(p.id),
                    "amount": str(p.amount),
                    "status": p.status,
                    "payment_method": p.payment_method,
                }
                for p in next_payments
            ]
        
        # Anúncios
        ads_stats = {
            "banners": {
                "total": AdBanner.objects.filter(establishment=establishment).count(),
                "active": AdBanner.objects.filter(establishment=establishment, is_active=True).count(),
            },
            "sponsored": {
                "total": SponsoredListing.objects.filter(establishment=establishment).count(),
                "active": SponsoredListing.objects.filter(establishment=establishment, is_active=True).count(),
            },
        }
        
        return Response({
            "establishment": {
                "id": str(establishment.id),
                "slug": establishment.slug,
                "name": establishment.name,
                "is_open_now": establishment.is_open_now(),
                "status": establishment.status,
            },
            "today": {
                "page_views": today_metrics.page_views if today_metrics else 0,
                "store_views": today_metrics.store_views if today_metrics else 0,
                "whatsapp_clicks": today_metrics.whatsapp_clicks if today_metrics else 0,
                "whatsapp_orders": today_metrics.whatsapp_orders if today_metrics else 0,
                "unique_visitors": today_metrics.unique_visitors if today_metrics else 0,
            },
            "week": {
                "total_views": week_metrics["total_views"] or 0,
                "total_store_views": week_metrics["total_store_views"] or 0,
                "total_whatsapp_clicks": week_metrics["total_whatsapp"] or 0,
                "total_orders": week_metrics["total_orders"] or 0,
                "avg_daily_visitors": round(week_metrics["avg_visitors"] or 0),
            },
            "month": {
                "total_views": month_metrics["total_views"] or 0,
                "total_whatsapp_clicks": month_metrics["total_whatsapp"] or 0,
                "total_orders": month_metrics["total_orders"] or 0,
            },
            "products": products_stats,
            "promotions": promos_stats,
            "subscription": sub_data,
            "ads": ads_stats,
        })