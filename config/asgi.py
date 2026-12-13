"""
ASGI config for Aberto Agora project.

This file is used by Daphne/Uvicorn for ASGI servers (WebSockets, etc.).
"""
import os
from django.core.asgi import get_asgi_application

# Definir configuração baseada no ambiente
env = os.environ.get("DJANGO_ENV", "development")
if env == "production":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")
elif env == "testing":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.testing")
else:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

# Initialize Django ASGI application early to ensure the AppRegistry
# is populated before importing code that may import ORM models.
django_asgi_app = get_asgi_application()

# Se precisar de WebSockets no futuro (Django Channels):
# from channels.routing import ProtocolTypeRouter, URLRouter
# from channels.auth import AuthMiddlewareStack
# from apps.core.routing import websocket_urlpatterns
#
# application = ProtocolTypeRouter({
#     "http": django_asgi_app,
#     "websocket": AuthMiddlewareStack(
#         URLRouter(websocket_urlpatterns)
#     ),
# })

application = django_asgi_app