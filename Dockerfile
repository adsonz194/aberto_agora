# Dockerfile para Aberto Agora - Multi-stage build
FROM python:3.12-slim as base

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc-dev \
    libpq-dev \
    libjpeg-dev \
    libpng-dev \
    libwebp-dev \
    zlib1g-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Criar usuário não-root
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Diretório de trabalho
WORKDIR /app

# Copiar requirements primeiro para cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ==============================================================================
# STAGE: DEVELOPMENT
# ==============================================================================
FROM base as development

# Instalar dependências de desenvolvimento
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

# Copiar código
COPY --chown=appuser:appuser . .

# Expor porta
EXPOSE 8000

# Comando padrão (sobrescrito no docker-compose)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ==============================================================================
# STAGE: PRODUCTION BUILD
# ==============================================================================
FROM base as production-build

# Copiar código
COPY --chown=appuser:appuser . .

# Coletar arquivos estáticos
RUN python manage.py collectstatic --noinput --clear

# Compilar mensagens
RUN python manage.py compilemessages

# ==============================================================================
# STAGE: PRODUCTION
# ==============================================================================
FROM python:3.12-slim as production

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_ENV=production

# Instalar dependências runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    libjpeg62-turbo \
    libpng16-16 \
    libwebp7 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Criar usuário
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Copiar dependências instaladas do base
COPY --from=base /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=base /usr/local/bin /usr/local/bin

# Copiar aplicação buildada
COPY --from=production-build --chown=appuser:appuser /app /app

# Criar diretórios necessários
RUN mkdir -p /app/logs /app/media /app/staticfiles && chown -R appuser:appuser /app

# Mudar para usuário não-root
USER appuser

# Expor porta
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

# Comando de produção (Gunicorn)
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4", "--threads", "2", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-"]