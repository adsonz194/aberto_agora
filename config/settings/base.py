"""
Configurações base do Django para o projeto Aberto Agora.

Este arquivo contém todas as configurações compartilhadas entre ambientes.
Configurações específicas de ambiente devem estar em development.py, production.py ou testing.py.
"""

import os
from pathlib import Path
import environ

# ==============================================================================
# PATHS
# ==============================================================================
BASE_DIR = Path(__file__).resolve().parent.parent.parent
APPS_DIR = BASE_DIR / "apps"
CONFIG_DIR = BASE_DIR / "config"

# ==============================================================================
# ENVIRONMENT VARIABLES
# ==============================================================================
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CSRF_TRUSTED_ORIGINS=(list, []),
    DATABASE_URL=(str, "postgresql://postgres:postgres@localhost:5432/aberto_agora"),
    REDIS_URL=(str, "redis://localhost:6379/0"),
    SECRET_KEY=(str, ""),
    CLOUDINARY_CLOUD_NAME=(str, ""),
    CLOUDINARY_API_KEY=(str, ""),
    CLOUDINARY_API_SECRET=(str, ""),
    CLOUDINARY_SECURE=(bool, True),
    EMAIL_BACKEND=(str, "django.core.mail.backends.console.EmailBackend"),
    EMAIL_HOST=(str, ""),
    EMAIL_PORT=(int, 587),
    EMAIL_USE_TLS=(bool, True),
    EMAIL_HOST_USER=(str, ""),
    EMAIL_HOST_PASSWORD=(str, ""),
    DEFAULT_FROM_EMAIL=(str, "Aberto Agora <noreply@abertoagora.com.br>"),
    ADMIN_EMAIL=(str, "admin@abertoagora.com.br"),
    FRONTEND_URL=(str, "http://localhost:8000"),
    ADMIN_SUBDOMAIN=(str, "gestao"),
    MERCHANT_SUBDOMAIN=(str, "painel"),
    SENTRY_DSN=(str, ""),
    SENTRY_ENVIRONMENT=(str, "development"),
    ENABLE_FREE_TRIAL=(bool, True),
    FREE_TRIAL_DAYS=(int, 7),
    ENABLE_PAYMENT_INTEGRATION=(bool, False),
    ENABLE_WHATSAPP_API=(bool, False),
    ENABLE_ANALYTICS=(bool, True),
    DATA_RETENTION_DAYS=(int, 2555),
    PRIVACY_POLICY_URL=(str, "https://abertoagora.com.br/privacidade"),
    TERMS_OF_SERVICE_URL=(str, "https://abertoagora.com.br/termos"),
)

# Ler arquivo .env se existir
environ.Env.read_env(BASE_DIR / ".env")

# ==============================================================================
# SECURITY
# ==============================================================================
SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

# HTTPS/SSL (configurar em production.py)
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

# ==============================================================================
# APPLICATION DEFINITION
# ==============================================================================
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "django.contrib.sitemaps",
    "django.contrib.humanize",
]

THIRD_PARTY_APPS = [
    # Authentication & Security
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.mfa",
    "allauth.mfa.totp",
    "allauth.mfa.recovery_codes",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "two_factor",
    "axes",
    "corsheaders",
    
    # Frontend & Templates
    "tailwind",
    "theme",
    "django_htmx",
    "compressor",
    
    # Utilities
    "django_celery_beat",
    "django_celery_results",
    "django_redis",
    "djmoney",
    "django_money_rates",
    "slugify",
    "django_extensions",
    
    # Storage
    "cloudinary",
    "cloudinary_storage",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.establishments",
    "apps.categories",
    "apps.products",
    "apps.promotions",
    "apps.advertising",
    "apps.subscriptions",
    "apps.analytics",
    "apps.administration",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ==============================================================================
# MIDDLEWARE
# ==============================================================================
MIDDLEWARE = [
    # Security
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    
    # Sessions & Auth
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "axes.middleware.AxesMiddleware",
    
    # Messages & HTMX
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    
    # Custom
    "apps.accounts.middleware.SubdomainMiddleware",
    "apps.analytics.middleware.AnalyticsMiddleware",
]

# ==============================================================================
# URLS & ROOT
# ==============================================================================
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ==============================================================================
# TEMPLATES
# ==============================================================================
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR / "templates",
            BASE_DIR / "templates" / "public",
            BASE_DIR / "templates" / "merchant",
            BASE_DIR / "templates" / "admin",
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "django.template.context_processors.tz",
                "apps.accounts.context_processors.subdomain_processor",
                "apps.establishments.context_processors.establishment_processor",
                "apps.core.context_processors.site_settings",
            ],
            "builtins": [
                "django.templatetags.static",
                "django.templatetags.i18n",
                "tailwind_tags",
            ],
        },
    },
]

# ==============================================================================
# DATABASE
# ==============================================================================
DATABASES = {
    "default": env.db("DATABASE_URL"),
}
DATABASES["default"]["ATOMIC_REQUESTS"] = True
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)
DATABASES["default"]["OPTIONS"] = {
    "connect_timeout": 10,
    "options": "-c statement_timeout=30000",
}

# ==============================================================================
# CACHING & REDIS
# ==============================================================================
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
            "SERIALIZER": "django_redis.serializers.msgpack.MSGPackSerializer",
        },
        "KEY_PREFIX": "aberto_agora",
        "TIMEOUT": 300,
    },
    "sessions": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
        "KEY_PREFIX": "aberto_agora_sessions",
        "TIMEOUT": 86400,
    },
}

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "sessions"
SESSION_COOKIE_AGE = 86400 * 30  # 30 dias
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# ==============================================================================
# CELERY
# ==============================================================================
CELERY_BROKER_URL = env("REDIS_URL")
CELERY_RESULT_BACKEND = "django-db"
CELERY_CACHE_BACKEND = "default"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "America/Bahia"
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_WORKER_PREFETCH_MULTIPLIER = 4
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

# ==============================================================================
# AUTHENTICATION & AUTHORIZATION
# ==============================================================================
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
    "axes.backends.AxesBackend",
]

LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "home"

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "apps.accounts.validators.CustomPasswordValidator"},
]

# ==============================================================================
# ALLAUTH CONFIGURATION
# ==============================================================================
SITE_ID = 1
ACCOUNT_AUTHENTICATION_METHOD = "email"
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_USERNAME_REQUIRED = False
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_ATTEMPTS_LIMIT = 5
ACCOUNT_LOGIN_ATTEMPTS_TIMEOUT = 300
ACCOUNT_SESSION_REMEMBER = True
ACCOUNT_LOGOUT_ON_GET = False
ACCOUNT_LOGOUT_REDIRECT_URL = "home"
ACCOUNT_SIGNUP_REDIRECT_URL = "dashboard"
ACCOUNT_ADAPTER = "apps.accounts.adapters.CustomAccountAdapter"
ACCOUNT_FORMS = {
    "signup": "apps.accounts.forms.CustomSignupForm",
    "login": "apps.accounts.forms.CustomLoginForm",
    "reset_password": "apps.accounts.forms.CustomResetPasswordForm",
    "reset_password_from_key": "apps.accounts.forms.CustomResetPasswordKeyForm",
}

# MFA
TWO_FACTOR_AUTH_REQUIRED_GROUPS = ["Administrators", "Merchants"]
TWO_FACTOR_PATCH_ADMIN = True
TWO_FACTOR_LOGIN_URL = "account_login"

# ==============================================================================
# AXES (Brute force protection)
# ==============================================================================
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # 1 hora
AXES_LOCKOUT_TEMPLATE = "account/lockout.html"
AXES_LOCKOUT_URL = "account_lockout"
AXES_ONLY_USER_FAILURES = False
AXES_LOCK_OUT_BY_COMBINATION_USER_AND_IP = True
AXES_RESET_ON_SUCCESS = True
AXES_VERBOSE = True
AXES_HANDLER = "axes.handlers.database.AxesDatabaseHandler"

# ==============================================================================
# INTERNATIONALIZATION
# ==============================================================================
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Bahia"
USE_I18N = True
USE_TZ = True

LANGUAGES = [
    ("pt-br", "Português (Brasil)"),
]

LOCALE_PATHS = [
    BASE_DIR / "locale",
]

# ==============================================================================
# STATIC & MEDIA FILES
# ==============================================================================
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [
    BASE_DIR / "static",
]
STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
    "compressor.finders.CompressorFinder",
]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Cloudinary Storage
DEFAULT_FILE_STORAGE = "cloudinary_storage.storage.MediaCloudinaryStorage"
CLOUDINARY_STORAGE = {
    "CLOUD_NAME": env("CLOUDINARY_CLOUD_NAME"),
    "API_KEY": env("CLOUDINARY_API_KEY"),
    "API_SECRET": env("CLOUDINARY_API_SECRET"),
    "SECURE": env("CLOUDINARY_SECURE"),
}

# Cloudinary settings
CLOUDINARY = {
    "cloud_name": env("CLOUDINARY_CLOUD_NAME"),
    "api_key": env("CLOUDINARY_API_KEY"),
    "api_secret": env("CLOUDINARY_API_SECRET"),
    "secure": env("CLOUDINARY_SECURE"),
}

# ==============================================================================
# COMPRESSOR
# ==============================================================================
COMPRESS_ENABLED = not DEBUG
COMPRESS_OFFLINE = True
COMPRESS_CSS_FILTERS = [
    "compressor.filters.css_default.CssAbsoluteFilter",
    "compressor.filters.cssmin.rCSSMinFilter",
]
COMPRESS_JS_FILTERS = [
    "compressor.filters.jsmin.rJSMinFilter",
]

# ==============================================================================
# TAILWIND
# ==============================================================================
TAILWIND_APP_NAME = "theme"
INTERNAL_IPS = ["127.0.0.1"]

# ==============================================================================
# DJANGO-MONEY
# ==============================================================================
CURRENCIES = ["BRL"]
DEFAULT_CURRENCY = "BRL"
EXCHANGE_RATE_BACKEND = "django_money_rates.utils.ExchangeRateBackend"

# ==============================================================================
# EMAIL
# ==============================================================================
EMAIL_BACKEND = env("EMAIL_BACKEND")
EMAIL_HOST = env("EMAIL_HOST")
EMAIL_PORT = env("EMAIL_PORT")
EMAIL_USE_TLS = env("EMAIL_USE_TLS")
EMAIL_HOST_USER = env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
ADMIN_EMAIL = env("ADMIN_EMAIL")

# ==============================================================================
# DJANGO REST FRAMEWORK
# ==============================================================================
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ],
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
    "DATETIME_FORMAT": "%d/%m/%Y %H:%M",
    "DATE_FORMAT": "%d/%m/%Y",
    "TIME_FORMAT": "%H:%M",
}

# ==============================================================================
# CORS
# ==============================================================================
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = DEBUG

# ==============================================================================
# LOGGING
# ==============================================================================
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {asctime} {message}",
            "style": "{",
        },
        "json": {
            "format": '{"level": "{levelname}", "time": "{asctime}", "module": "{module}", "message": "{message}"}',
            "style": "{",
        },
    },
    "filters": {
        "require_debug_true": {
            "()": "django.utils.log.RequireDebugTrue",
        },
        "require_debug_false": {
            "()": "django.utils.log.RequireDebugFalse",
        },
    },
    "handlers": {
        "console": {
            "level": "INFO",
            "filters": ["require_debug_true"],
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
        "file": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": BASE_DIR / "logs" / "django.log",
            "maxBytes": 1024 * 1024 * 10,  # 10MB
            "backupCount": 10,
            "formatter": "verbose",
        },
        "error_file": {
            "level": "ERROR",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": BASE_DIR / "logs" / "errors.log",
            "maxBytes": 1024 * 1024 * 10,
            "backupCount": 10,
            "formatter": "verbose",
        },
        "security_file": {
            "level": "WARNING",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": BASE_DIR / "logs" / "security.log",
            "maxBytes": 1024 * 1024 * 10,
            "backupCount": 10,
            "formatter": "json",
        },
    },
    "root": {
        "handlers": ["console", "file"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["error_file"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["security_file"],
            "level": "WARNING",
            "propagate": False,
        },
        "apps": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "axes": {
            "handlers": ["security_file"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

# ==============================================================================
# DEFAULT AUTO FIELD
# ==============================================================================
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ==============================================================================
# CUSTOM SETTINGS
# ==============================================================================
# Feature flags
ENABLE_FREE_TRIAL = env("ENABLE_FREE_TRIAL")
FREE_TRIAL_DAYS = env("FREE_TRIAL_DAYS")
ENABLE_PAYMENT_INTEGRATION = env("ENABLE_PAYMENT_INTEGRATION")
ENABLE_WHATSAPP_API = env("ENABLE_WHATSAPP_API")
ENABLE_ANALYTICS = env("ENABLE_ANALYTICS")

# Subdomains
ADMIN_SUBDOMAIN = env("ADMIN_SUBDOMAIN")
MERCHANT_SUBDOMAIN = env("MERCHANT_SUBDOMAIN")

# Business settings
DATA_RETENTION_DAYS = env("DATA_RETENTION_DAYS")
PRIVACY_POLICY_URL = env("PRIVACY_POLICY_URL")
TERMS_OF_SERVICE_URL = env("TERMS_OF_SERVICE_URL")

# Frontend URL
FRONTEND_URL = env("FRONTEND_URL")

# ==============================================================================
# PLANS CONFIGURATION (Preços e benefícios - gerenciados via admin)
# ==============================================================================
PLAN_BASIC_DEFAULT_PRICE = "39.90"
PLAN_PROFESSIONAL_DEFAULT_PRICE = "69.90"
PLAN_PREMIUM_DEFAULT_PRICE = "119.90"

# Promoção de lançamento
LAUNCH_PROMOTION_DAYS = 365  # 12 meses
LAUNCH_PROMOTION_LIMIT = 30  # Primeiros 30 estabelecimentos
LAUNCH_BASIC_PRICE = "29.90"
LAUNCH_PROFESSIONAL_PRICE = "49.90"
LAUNCH_PREMIUM_PRICE = "89.90"