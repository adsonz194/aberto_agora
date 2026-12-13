# Aberto Agora 🏪

> Marketplace regional para Mata de São João e cidades próximas na Bahia

[![Django](https://img.shields.io/badge/Django-5.0-green.svg)](https://djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue.svg)](https://postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7-red.svg)](https://redis.io/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-38B2AC.svg)](https://tailwindcss.com/)
[![HTMX](https://img.shields.io/badge/HTMX-1.9-38B2AC.svg)](https://htmx.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com/)

## 📋 Visão Geral

O **Aberto Agora** é uma plataforma web completa para divulgação de estabelecimentos comerciais na região de Mata de São João, BA. Funciona como um marketplace regional onde consumidores encontram restaurantes, lanchonetes, pizzarias, mercados, cafeterias e outros negócios locais.

### ✨ Principais Funcionalidades

#### 🛍️ Para Consumidores (Área Pública)
- **Busca inteligente** por nome, produto, categoria ou localização
- **Filtros avançados**: abertos agora, categoria, cidade, promoções, destaques
- **Páginas de estabelecimentos** com cardápio digital, fotos, preços, horários
- **Pedidos via WhatsApp** com carrinho, adicionais, observações
- **Promoções e campanhas** em destaque
- **Design responsivo** mobile-first

#### 🏪 Para Comerciantes (Painel do Comerciante)
- **Dashboard** com métricas: visualizações, cliques no WhatsApp, produtos mais vistos
- **Gestão completa do cardápio**: categorias, produtos, fotos, preços, adicionais
- **Horários de funcionamento** com suporte a madrugada e exceções
- **Promoções** personalizadas com regras flexíveis
- **Assinaturas e cobranças** com histórico de pagamentos
- **Configurações** de notificações, integrações, SEO

#### ⚙️ Para Administradores (Painel Admin)
- **Gestão de estabelecimentos**: aprovação, edição, suspensão, reativação
- **Gestão de usuários** e permissões (RBAC)
- **Planos e assinaturas** configuráveis sem deploy
- **Publicidade**: banners, patrocinados, campanhas, relatórios
- **Analytics** da plataforma com métricas de negócio
- **Auditoria** completa de ações sensíveis

### 💰 Modelo de Negócio

| Plano | Preço/Mês | Principais Benefícios |
|-------|-----------|----------------------|
| **Básico** | R$ 39,90 | Página exclusiva, cardápio, WhatsApp, buscas |
| **Profissional** | R$ 69,90 | + Destaque nas categorias, campanhas, analytics |
| **Premium** | R$ 119,90 | + Destaque na homepage, banners, relatório mensal |

**Promoção de Lançamento** (primeiros 30 estabelecimentos, 12 meses):
- Básico: R$ 29,90 | Profissional: R$ 49,90 | Premium: R$ 89,90

## 🛠️ Stack Tecnológica

### Backend
- **Django 5.0** - Framework web robusto e seguro
- **PostgreSQL 16** - Banco de dados relacional avançado
- **Redis 7** - Cache, sessões, filas (Celery)
- **Django REST Framework** - APIs para HTMX e integrações
- **Celery + Celery Beat** - Tarefas assíncronas e agendadas

### Frontend
- **TailwindCSS 3.4** - Utility-first CSS framework
- **HTMX 1.9** - Interatividade sem JavaScript complexo
- **Alpine.js 3** - Pequenos componentes reativos
- **Django Templates** - Server-side rendering otimizado

### Infraestrutura & DevOps
- **Docker + Docker Compose** - Containerização completa
- **Nginx** - Reverse proxy, SSL, rate limiting
- **Gunicorn** - WSGI server de produção
- **GitHub Actions** - CI/CD automatizado
- **Cloudinary** - Armazenamento e otimização de imagens
- **Sentry** - Monitoramento de erros

### Segurança & Qualidade
- **django-allauth + 2FA** - Autenticação robusta
- **django-axes** - Proteção contra brute force
- **CSP, HSTS, CSRF** - Headers de segurança
- **Pre-commit hooks** - Black, isort, flake8, mypy, bandit
- **Testes** - pytest com coverage > 80%

## 🚀 Início Rápido

### Pré-requisitos
- Docker 24+ e Docker Compose 2+
- Git
- (Opcional) Python 3.12 para desenvolvimento local

### Com Docker (Recomendado)

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/aberto-agora.git
cd aberto-agora

# Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# Suba o ambiente de desenvolvimento
docker-compose -f docker-compose.dev.yml up -d

# Execute migrações
docker-compose -f docker-compose.dev.yml exec app python manage.py migrate

# Crie superusuário
docker-compose -f docker-compose.dev.yml exec app python manage.py createsuperuser

# Acesse: http://localhost:8000
```

### Desenvolvimento Local (sem Docker)

```bash
# Crie virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instale dependências
pip install -r requirements.txt -r requirements-dev.txt

# Configure banco PostgreSQL e Redis localmente
# Configure .env

# Execute migrações
python manage.py migrate

# Inicie servidor
python manage.py runserver
```

## 📁 Estrutura do Projeto

```
aberto-agora/
├── apps/                    # Aplicações Django (modulares)
│   ├── accounts/           # Usuários, autenticação, perfis
│   ├── establishments/     # Estabelecimentos, cidades, horários
│   ├── categories/         # Categorias de cardápio, atributos
│   ├── products/           # Produtos, adicionais, variações, carrinho
│   ├── promotions/         # Promoções, cupons, campanhas
│   ├── advertising/        # Banners, patrocinados, campanhas ads
│   ├── subscriptions/      # Planos, assinaturas, pagamentos, notas fiscais
│   ├── analytics/          # Eventos, métricas, relatórios, auditoria
│   ├── administration/     # Configurações globais, templates, logs
│   └── core/               # Utilitários, base models, exceptions
├── config/                 # Configurações Django
│   ├── settings/           # base, development, production, testing
│   ├── urls.py             # Roteamento principal (subdomínios)
│   └── wsgi/asgi.py        # Entry points
├── templates/              # Templates organizados por área
│   ├── base.html           # Layout principal
│   ├── public/             # Área pública (marketplace)
│   ├── merchant/           # Painel do comerciante
│   ├── admin/              # Painel administrativo
│   ├── account/            # Autenticação (allauth overrides)
│   ├── store/              # Páginas de loja (/loja/)
│   └── errors/             # 404, 500, maintenance, offline
├── static/                 # Assets estáticos
│   ├── css/styles.css      # Tailwind + componentes customizados
│   ├── js/                 # Alpine.js components
│   └── icons/              # Favicons, PWA icons
├── media/                  # Uploads de usuário (desenvolvimento)
├── nginx/                  # Configuração Nginx
├── scripts/                # Scripts utilitários (init-db, etc)
├── docker-compose*.yml     # Orquestração de containers
├── Dockerfile              # Multi-stage build
├── requirements*.txt       # Dependências Python
└── .github/workflows/      # CI/CD pipelines
```

## 🌐 Subdomínios e Roteamento

| Subdomínio | Área | Descrição |
|------------|------|-----------|
| `abertoagora.com.br` | Pública | Marketplace para consumidores |
| `painel.abertoagora.com.br` | Comerciante | Dashboard e gestão do estabelecimento |
| `gestao.abertoagora.com.br` | Admin | Painel administrativo da plataforma |

## 🔐 Segurança

- **Autenticação**: Email + senha forte, 2FA (TOTP), recuperação de senha segura
- **Autorização**: RBAC com papéis (Admin, Merchant, Manager, Staff, Customer)
- **Proteção**: Rate limiting, brute force protection, CSRF, CSP, HSTS
- **Isolamento**: Dados de estabelecimento isolados por `EstablishmentUser`
- **LGPD**: Consentimentos, exclusão de dados, retenção configurável
- **Auditoria**: Log de todas as ações sensíveis

## 📱 PWA (Progressive Web App)

- Manifest.json configurado
- Service Worker para offline
- Ícones adaptativos
- Shortcuts para ações rápidas
- Installable no mobile/desktop

## 🧪 Testes

```bash
# Executar todos os testes
pytest

# Com coverage
pytest --cov=apps --cov-report=html

# Testes específicos
pytest apps/establishments/tests/
pytest apps/products/tests/test_models.py::TestProduct

# Paralelo
pytest -n auto
```

## 📚 Documentação

- [Guia de Contribuição](CONTRIBUTING.md)
- [Arquitetura](docs/architecture.md)
- [API Reference](docs/api.md)
- [Deployment](docs/deployment.md)
- [Segurança](docs/security.md)

## 🤝 Contribuindo

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -m 'feat: adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

Veja [CONTRIBUTING.md](CONTRIBUTING.md) para detalhes.

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 👥 Equipe

- **Desenvolvimento**: [Seu Nome](https://github.com/seu-usuario)
- **Design**: [Designer](https://github.com/designer)
- **Produto**: [Product Owner](https://github.com/po)

## 📞 Suporte

- **Email**: suporte@abertoagora.com.br
- **WhatsApp**: +55 71 99999-9999
- **Issues**: [GitHub Issues](https://github.com/seu-usuario/aberto-agora/issues)

---

<div align="center">
  <strong>Feito com ❤️ para a Bahia</strong>
  <br>
  <sub>Aberto Agora © 2026 - Todos os direitos reservados</sub>
</div>