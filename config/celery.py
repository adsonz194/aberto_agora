# config/celery.py
import os
from celery import Celery
from celery.schedules import crontab

# Set default Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

app = Celery("aberto_agora")

# Configuração do broker (Redis)
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover tasks
app.autodiscover_tasks([
    "apps.analytics.tasks",
    "apps.subscriptions.tasks",
    "apps.accounts.tasks",
])

# Configurações de beat (scheduler)
app.conf.beat_schedule = {
    # Métricas diárias - 02:00
    "aggregate-daily-metrics": {
        "task": "apps.analytics.tasks.aggregate_daily_metrics",
        "schedule": crontab(hour=2, minute=0),
    },
    # Métricas da plataforma - 03:00
    "aggregate-platform-metrics": {
        "task": "apps.analytics.tasks.aggregate_platform_metrics",
        "schedule": crontab(hour=3, minute=0),
    },
    # Limpeza de dados antigos - 04:00 (domingo)
    "cleanup-old-analytics": {
        "task": "apps.analytics.tasks.cleanup_old_analytics_data",
        "schedule": crontab(hour=4, minute=0, day_of_week=0),
    },
    # Verificar assinaturas vencendo - 06:00
    "check-subscription-renewals": {
        "task": "apps.subscriptions.tasks.check_upcoming_renewals",
        "schedule": crontab(hour=6, minute=0),
    },
    # Processar pagamentos pendentes - a cada 10 min
    "process-pending-payments": {
        "task": "apps.subscriptions.tasks.process_pending_payments",
        "schedule": crontab(minute="*/10"),
    },
    # Enviar notificações de renovação - 07:00
    "send-renewal-notices": {
        "task": "apps.subscriptions.tasks.send_renewal_notices",
        "schedule": crontab(hour=7, minute=0),
    },
    # Verificar expiração de trials - 08:00
    "check-trial-expirations": {
        "task": "apps.subscriptions.tasks.check_trial_expirations",
        "schedule": crontab(hour=8, minute=0),
    },
}

# Timezone
app.conf.timezone = "America/Bahia"
app.conf.enable_utc = True

# Serialization
app.conf.task_serializer = "json"
app.conf.result_serializer = "json"
app.conf.accept_content = ["json"]

# Task routing
app.conf.task_routes = {
    "apps.analytics.tasks.*": {"queue": "analytics"},
    "apps.subscriptions.tasks.*": {"queue": "payments"},
    "apps.accounts.tasks.*": {"queue": "default"},
}

# Worker config
app.conf.worker_prefetch_multiplier = 4
app.conf.task_acks_late = True
app.conf.worker_max_tasks_per_child = 1000

# Result backend
app.conf.result_backend = "django-db"
app.conf.result_extended = True
app.conf.result_expires = 86400  # 24h

# Monitoring
app.conf.worker_send_task_events = True
app.conf.task_send_sent_event = True


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")