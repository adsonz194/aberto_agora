"""
URLs para robots.txt (já tratado na view principal).
Este arquivo existe para compatibilidade com include().
"""
from django.urls import path
from apps.core.views import RobotsTxtView

app_name = "robots"

urlpatterns = [
    path("", RobotsTxtView.as_view(), name="robots"),
]