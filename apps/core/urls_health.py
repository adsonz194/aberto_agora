"""
URLs de health check detalhado.
"""
from django.urls import path
from apps.core.views import HealthCheckView

app_name = "health"

urlpatterns = [
    path("", HealthCheckView.as_view(), name="health"),
    path("readiness/", HealthCheckView.as_view(), name="readiness"),
    path("liveness/", HealthCheckView.as_view(), name="liveness"),
]