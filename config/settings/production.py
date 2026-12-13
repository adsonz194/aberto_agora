"""
Configurações de produção para o Aberto Agora.
"""
from .base import *
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.logging import LoggingIntegration

# ==============================================================================
# SECURITY - Produção
# ==============================================================================
DEBUG = False

# Hosts devem ser configurados via variável de ambiente
# ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# HTTPS obrigatório
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# HSTS
SECURE_HSTS_SECONDS = 31536000  # 1 ano
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Headers de segurança adicionais
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# CSP - Content Security Policy (configurar conforme necessidade)
# SECURE_CSP_DEFAULT_SRC = ["'self'"]
# SECURE_CSP_SCRIPT_SRC = ["'self'", "'unsafe-inline'"]
# SECURE_CSP_STYLE_SRC = ["'self'", "'unsafe-inline'"]
# SECURE_CSP_IMG_SRC = ["'self'", "data:", "https://res.cloudinary.com"]
# SECURE_CSP_FONT_SRC = ["'self'", "https://fonts.gstatic.com"]
# SECURE_CSP_CONNECT_SRC = ["'self'", "https://api.cloudinary.com"]

# ==============================================================================
# STATIC & MEDIA FILES - Produção
# ==============================================================================
# WhiteNoise para servir arquivos estáticos
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = False
WHITENOISE_MAX_AGE = 31536000  # 1 ano

# Compressor
COMPRESS_ENABLED = True
COMPRESS_OFFLINE = True

# Cloudinary para media files
DEFAULT_FILE_STORAGE = "cloudinary_storage.storage.MediaCloudinaryStorage"

# ==============================================================================
# DATABASE - Otimizações de produção
# ==============================================================================
DATABASES["default"]["CONN_MAX_AGE"] = 60
DATABASES["default"]["OPTIONS"]["MAX_CONNS"] = 20

# ==============================================================================
# CACHE - Redis com configurações de produção
# ==============================================================================
CACHES["default"]["OPTIONS"]["CONNECTION_POOL_KWARGS"] = {
    "max_connections": 50,
    "retry_on_timeout": True,
}
CACHES["default"]["TIMEOUT"] = 600

# ==============================================================================
# SESSION - Configurações de produção
# ==============================================================================
SESSION_COOKIE_AGE = 86400 * 14  # 2 semanas
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True

# ==============================================================================
# EMAIL - Produção
# ==============================================================================
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST")
EMAIL_PORT = env("EMAIL_PORT")
EMAIL_USE_TLS = env("EMAIL_USE_TLS")
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")

# ==============================================================================
# CELERY - Produção
# ==============================================================================
CELERY_TASK_ALWAYS_EAGER = False
CELERY_WORKER_PREFETCH_MULTIPLIER = 4
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000

# ==============================================================================
# SENTRY - Monitoramento de erros
# ==============================================================================
SENTRY_DSN = env("SENTRY_DSN")
if SENTRY_DSN:
    sentry_logging = LoggingIntegration(
        level=logging.INFO,
        event_level=logging.ERROR,
    )
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
            CeleryIntegration(),
            RedisIntegration(),
            sentry_logging,
        ],
        environment=env("SENTRY_ENVIRONMENT"),
        traces_sample_rate=0.1,
        profiles_sample_rate=0.1,
        send_default_pii=False,
        max_breadcrumbs=50,
        attach_stacktrace=True,
    )

# ==============================================================================
# LOGGING - Produção
# ==============================================================================
LOGGING["handlers"]["console"]["level"] = "WARNING"
LOGGING["root"]["level"] = "WARNING"
LOGGING["loggers"]["django"]["level"] = "WARNING"
LOGGING["loggers"]["apps"]["level"] = "INFO"

# ==============================================================================
# CORS - Produção
# ==============================================================================
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS")

# ==============================================================================
# ADMIN SUBDOMAIN - Produção
# ==============================================================================
ADMIN_SUBDOMAIN = env("ADMIN_SUBDOMAIN")
MERCHANT_SUBDOMAIN = env("MERCHANT_SUBDOMAIN")

# ==============================================================================
# FEATURE FLAGS - Produção
# ==============================================================================
ENABLE_PAYMENT_INTEGRATION = env("ENABLE_PAYMENT_INTEGRATION")
ENABLE_WHATSAPP_API = env("ENABLE_WHATSAPP_API")
ENABLE_ANALYTICS = env("ENABLE_ANALYTICS")

# ==============================================================================
# HEALTH CHECKS
# ==============================================================================
# Adicionar se usar django-health-check
# INSTALLED_APPS += ["health_check", "health_check.db", "health_check.cache", "health_check.storage"]