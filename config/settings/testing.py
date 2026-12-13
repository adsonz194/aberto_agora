"""
Configurações de teste para o Aberto Agora.
"""
from .base import *

# ==============================================================================
# TESTING OVERRIDES
# ==============================================================================
DEBUG = False

# Database em memória para testes rápidos
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Desabilitar migrações para testes mais rápidos
class DisableMigrations:
    def __contains__(self, item):
        return True
    
    def __getitem__(self, item):
        return None

MIGRATION_MODULES = DisableMigrations()

# Password hashing rápido para testes
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Email em memória
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Cache em memória
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-cache",
    },
    "sessions": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test-sessions",
    },
}

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "sessions"

# Celery síncrono
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache"

# Media files em temp
import tempfile
MEDIA_ROOT = tempfile.mkdtemp()

# Desabilitar Sentry
SENTRY_DSN = ""

# Logging mínimo
LOGGING["handlers"]["console"]["level"] = "WARNING"
LOGGING["root"]["level"] = "WARNING"
for logger in LOGGING["loggers"]:
    LOGGING["loggers"][logger]["level"] = "WARNING"

# Desabilitar axes para testes
AXES_ENABLED = False

# Desabilitar 2FA para testes
TWO_FACTOR_AUTH_REQUIRED_GROUPS = []

# Desabilitar compressor
COMPRESS_ENABLED = False

# Hosts
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = ["http://testserver"]

# Feature flags para testes
ENABLE_FREE_TRIAL = True
FREE_TRIAL_DAYS = 7
ENABLE_PAYMENT_INTEGRATION = False
ENABLE_WHATSAPP_API = False
ENABLE_ANALYTICS = False

# Tailwind
TAILWIND_APP_NAME = "theme"

# Custom test settings
TEST_RUNNER = "django.test.runner.DiscoverRunner"