"""
WSGI config for Aberto Agora project.

This file is used by Gunicorn in production.
"""
import os
from django.core.wsgi import get_wsgi_application

# Definir configuração baseada no ambiente
env = os.environ.get("DJANGO_ENV", "development")
if env == "production":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")
elif env == "testing":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.testing")
else:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

application = get_wsgi_application()