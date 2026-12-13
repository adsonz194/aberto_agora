"""
Configurações de desenvolvimento para o Aberto Agora.
"""
from .base import *

# ==============================================================================
# DEVELOPMENT OVERRIDES
# ==============================================================================
DEBUG = True

# Segurança relaxada para desenvolvimento
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Hosts permitidos
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "[::1]"]
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://0.0.0.0:8000",
]

# Email para console
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ==============================================================================
# DEBUG TOOLBAR
# ==============================================================================
INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")

INTERNAL_IPS = [
    "127.0.0.1",
    "localhost",
]

DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": lambda request: DEBUG,
    "SHOW_COLLAPSED": True,
    "ENABLE_STACKTRACES": True,
}

# ==============================================================================
# DJANGO EXTENSIONS
# ==============================================================================
SHELL_PLUS = "ipython"
SHELL_PLUS_PRINT_SQL = True
SHELL_PLUS_IMPORTS = [
    "from django.contrib.auth import get_user_model",
    "from apps.accounts.models import User",
    "from apps.establishments.models import Establishment",
    "from apps.categories.models import Category",
    "from apps.products.models import Product",
    "from apps.subscriptions.models import Plan, Subscription",
    "from decimal import Decimal",
    "from datetime import datetime, timedelta",
]

# ==============================================================================
# CELERY - Executar tarefas sincronamente em desenvolvimento
# ==============================================================================
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# ==============================================================================
# CACHE - Usar local memory em desenvolvimento
# ==============================================================================
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "aberto-agora-dev",
    },
    "sessions": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "aberto-agora-sessions-dev",
    },
}

SESSION_ENGINE = "django.contrib.sessions.backends.db"

# ==============================================================================
# LOGGING - Mais verboso em desenvolvimento
# ==============================================================================
LOGGING["loggers"]["django.db.backends"] = {
    "handlers": ["console"],
    "level": "DEBUG",
    "propagate": False,
}

# ==============================================================================
# TAILWIND - Modo desenvolvimento
# ==============================================================================
# TAILWIND_CSS_PATH = "css/styles.css"  # Se necessário

# ==============================================================================
# SENTRY - Desabilitado em desenvolvimento (ou usar DSN de dev)
# ==============================================================================
SENTRY_DSN = ""