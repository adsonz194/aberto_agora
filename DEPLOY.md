# Deploy no Render - Guia Completo

## 📋 Pré-requisitos

- Conta no [Render](https://render.com)
- Conta no [GitHub](https://github.com) ou [GitLab](https://gitlab.com)
- Conta no [Mercado Pago](https://www.mercadopago.com.br) (produção)
- Conta no [Cloudinary](https://cloudinary.com) (imagens)
- Conta no [Gmail](https://gmail.com) com App Password

---

## 🚀 Passo a Passo

### 1. Preparar Repositório

```bash
# Clone e configure
git clone https://github.com/seu-usuario/aberto-agora.git
cd aberto-agora

# Configure .env.local para desenvolvimento (NÃO commite)
cp .env.example .env.local
# Edite .env.local com suas credenciais de desenvolvimento

# Commit e push
git add .
git commit -m "feat: initial commit - Aberto Agora API"
git push origin main
```

### 2. Criar Serviços no Render Dashboard

#### 2.1 PostgreSQL Database
1. Dashboard → **New** → **PostgreSQL**
2. Name: `aberto-agora-db`
3. Plan: **Starter** (grátis 90 dias, depois $7/mês)
4. Region: **Oregon** (ou São Paulo)
5. Anote: `Internal Database URL` (será injetada automaticamente)

#### 2.2 Redis
1. Dashboard → **New** → **Redis**
2. Name: `aberto-agora-redis`
3. Plan: **Starter** (grátis 90 dias, depois $7/mês)
4. Maxmemory Policy: `allkeys-lru`
5. Anote: `Internal Connection URL` (será injetada automaticamente)

#### 2.3 Web Service (API)
1. Dashboard → **New** → **Web Service**
2. Connect: **GitHub/GitLab** → Selecione repo `aberto-agora`
3. Configurações:
   - Name: `aberto-agora-api`
   - Runtime: `Python 3.12`
   - Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput`
   - Start Command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 4 --threads 2 --timeout 120`
   - Health Check Path: `/health/`
   - Auto-Deploy: **Yes**

#### 2.4 Background Worker (Celery)
1. Dashboard → **New** → **Background Worker**
2. Same repo
3. Name: `aberto-agora-celery`
4. Start Command: `celery -A config worker -l INFO --concurrency=4 --max-tasks-per-child=1000 -Q default,analytics,payments`

#### 2.5 Cron Job (Celery Beat)
1. Dashboard → **New** → **Cron Job**
2. Same repo
3. Name: `aberto-agora-beat`
4. Schedule: `* * * * *` (a cada minuto)
3. Start Command: `celery -A config beat -l INFO --scheduler django_celery_beat.schedulers:DatabaseScheduler`

---

### 3. Configurar Environment Variables (CRÍTICO)

No **Web Service** → **Environment**, adicione:

| Key | Value | Onde conseguir |
|-----|-------|----------------|
| `DJANGO_SECRET_KEY` | **Generate Value** (clique no botão) | Render gera automaticamente |
| `GMAIL_USER` | `seu-email@gmail.com` | Seu Gmail |
| `GMAIL_APP_PASSWORD` | `abcd-efgh-ijkl-mnop` | Google Account → Security → App Passwords |
| `MERCADOPAGO_CLIENT_ID` | `APP_USR-xxx` | Mercado Pago → Credenciais |
| `MERCADOPAGO_CLIENT_SECRET` | `xxx` | Mercado Pago → Credenciais |
| `MERCADOPAGO_WEBHOOK_SECRET` | `whsec_xxx` | Mercado Pago → Webhooks |
| `ADMIN_EMAIL` | `admin@seudominio.com` | Seu email admin |
| `ADMIN_PASSWORD_HASH` | `$2b$12$...` | Gere localmente (ver abaixo) |
| `CLOUDINARY_CLOUD_NAME` | `seu-cloud` | Cloudinary Dashboard |
| `CLOUDINARY_API_KEY` | `123456789012345` | Cloudinary Dashboard |
| `CLOUDINARY_API_SECRET` | `xxx` | Cloudinary Dashboard |
| `FRONTEND_URL` | `https://seu-frontend.vercel.app` | URL do seu frontend |
| `DJANGO_DEBUG` | `False` | Fixo |
| `DJANGO_ALLOWED_HOSTS` | `.onrender.com,api.seudominio.com` | Seus domínios |
| `ENABLE_PAYMENT_INTEGRATION` | `True` | Fixo |
| `ENABLE_FREE_TRIAL` | `True` | Fixo |
| `FREE_TRIAL_DAYS` | `7` | Fixo |

**⚠️ IMPORTANTE**: As mesmas variáveis devem ser copiadas para **Background Worker** e **Cron Job** (use "Copy from another service" no Render).

---

### 4. Gerar ADMIN_PASSWORD_HASH

Execute localmente:

```bash
python -c "
import bcrypt
senha = 'SuaSenhaMuitoForte123!@#'  # Troque por senha forte
hash_bytes = bcrypt.hashpw(senha.encode(), bcrypt.gensalt(rounds=12))
print(hash_bytes.decode())
"
```

Copie a saída (começa com `$2b$12$...`) e cole no `ADMIN_PASSWORD_HASH` no Render.

---

### 5. Configurar Mercado Pago Webhook

No **Mercado Pago Developers** → **Webhooks**:
1. Nova notificação
2. URL: `https://api.abertoagora.com.br/api/v1/webhooks/mercadopago/`
2. Eventos: `payment`, `preapproval`, `preapproval_plan`
3. Salve o `Webhook Secret` → Cole no `MERCADOPAGO_WEBHOOK_SECRET`

---

### 6. Configurar Gmail App Password

1. Acesse: https://myaccount.google.com/security
2. Ative **Verificação em 2 etapas**
3. **Senhas de app** → Criar nova → "Aberto Agora API"
4. Copie a senha de 16 caracteres (sem espaços) → `GMAIL_APP_PASSWORD`

---

### 7. Configurar Cloudinary

1. Dashboard Cloudinary → **Settings** → **Upload**
2. **Upload presets** → Adicionar:
   - Nome: `aberto_agora_store_logo`
   - Pasta: `aberto-agora/establishments/{establishment_id}/logos/`
   - Transformações: `w_800,h_800,c_limit,f_auto,q_auto`
   - Formatos permitidos: `jpg,png,webp`

---

### 8. Deploy e Verificação

```bash
# Push final
git add .
git commit -m "chore: configure for Render deploy"
git push origin main
```

No Render Dashboard:
1. Aguarde build terminar (logs em tempo real)
2. Acesse: `https://aberto-agora-api.onrender.com/health/`
3. Deve retornar: `{"status":"healthy","database":"healthy","cache":"healthy","storage":"healthy"}`

---

### 9. Configurar Domínio Personalizado (Opcional)

No Web Service → **Settings** → **Custom Domains**:
1. Adicione: `api.seudominio.com.br`
2. Configure DNS:
   - Tipo: `CNAME`
   - Nome: `api`
   - Valor: `aberto-agora-api.onrender.com`
3. Aguarde SSL (automático via Let's Encrypt)

---

### 9. Frontend (Vercel/Netlify) - Separado

O frontend é **totalmente separado** do backend:

```bash
# No repo do frontend
vercel --prod
# ou
netlify deploy --prod
```

Variáveis do Frontend (`.env.production`):
```env
NEXT_PUBLIC_API_URL=https://api.abertoagora.com.br/api/v1
NEXT_PUBLIC_GOOGLE_MAPS_KEY=AIza...  # Se usar Maps
```

**NUNCA** coloque segredos do backend no frontend!

---

## 🔐 Checklist de Segurança Pós-Deploy

- [ ] `DJANGO_SECRET_KEY` gerado pelo Render (não no código)
- [ ] `DATABASE_URL` e `REDIS_URL` linkados (não no código)
- [ ] Todos os secrets no Render Dashboard
- [ ] `FRONTEND_URL` aponta para domínio do frontend
- [ ] `CORS_ALLOWED_ORIGINS` = apenas `[FRONTEND_URL]`
- [ ] `ALLOWED_HOSTS` = apenas `.onrender.com` + domínio customizado
- [ ] `DEBUG=False` forçado
- [ ] `SECURE_SSL_REDIRECT=True`
- [ ] Admin Django protegido (IP allowlist se possível)
- [ ] API docs desabilitados (`ENABLE_API_DOCS=false`)
- [ ] Rate limiting funcionando
- [ ] Webhook Mercado Pago validando HMAC
- [ ] Logs em JSON sem dados sensíveis

---

## 📊 Monitoramento

### Logs
- Render Dashboard → Logs (tempo real)
- Estruturados em JSON (sem segredos)

### Health Checks
- `/health/` - Render monitora automaticamente
- `/health/readiness` - Para load balancer
- `/health/liveness` - Para Kubernetes

### Métricas
- Dashboard Render → Metrics (CPU, RAM, Requests)
- Sentry (se configurado) → Errors & Performance

---

## 🔄 Atualizações

```bash
# Desenvolvimento local
git checkout -b feature/nova-funcionalidade
# ... código ...
git commit -m "feat: nova funcionalidade"
git push origin feature/nova-funcionalidade
# PR → Review → Merge na main

# Deploy automático no push para main
# Render detecta push → Build → Deploy
# Zero downtime (rolling deploy)
```

---

## 🆘 Troubleshooting

### Build falha
- Verifique logs no Render Dashboard
- Comum: dependências faltando no `requirements.txt`
- `python manage.py check --deploy` localmente

### Migração falha
- `python manage.py migrate --plan` local
- Verifique conflitos de migração

### Webhook não chega
- Teste: `curl -X POST https://api.seu.com/api/v1/webhooks/mercadopago/ -H "Content-Type: application/json" -d '{"type":"test"}'`
- Verifique `MERCADOPAGO_WEBHOOK_SECRET`
- Logs no Render → Web Service → Logs

### Celery não processa
- Verifique Redis conectado
- Logs no Background Worker
- `celery -A config inspect active`

---

## 📞 Suporte

- Render Support: support@render.com
- Mercado Pago: developers.mercadopago.com.br
- Cloudinary: support.cloudinary.com