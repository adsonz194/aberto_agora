# Guia de Contribuição - Aberto Agora

Obrigado por considerar contribuir para o Aberto Agora! 🎉

Este documento descreve o processo para contribuir com código, documentação, relatórios de bugs e sugestões de funcionalidades.

## 📋 Índice

- [Código de Conduta](#código-de-conduta)
- [Como Contribuir](#como-contribuir)
- [Configuração do Ambiente](#configuração-do-ambiente)
- [Padrões de Código](#padrões-de-código)
- [Processo de Pull Request](#processo-de-pull-request)
- [Testes](#testes)
- [Documentação](#documentação)
- [Reportando Bugs](#reportando-bugs)
- [Sugerindo Funcionalidades](#sugerindo-funcionalidades)

## 🤝 Código de Conduta

Este projeto segue o [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/). Ao participar, você concorda em manter este padrão.

### Nossos Padrões

- **Seja respeitoso** e inclusivo
- **Aceite críticas construtivas** com gratidão
- **Foque no que é melhor** para a comunidade
- **Mostre empatia** com outros contribuidores

## 🛠️ Como Contribuir

### Tipos de Contribuição

1. **Correção de Bugs** 🐛
2. **Novas Funcionalidades** ✨
3. **Melhorias de Performance** ⚡
4. **Documentação** 📚
5. **Testes** 🧪
6. **Refatoração** ♻️
7. **Traduções** 🌐

### Primeira Contribuição?

Procure por issues com a label `good first issue` ou `help wanted`.

## 💻 Configuração do Ambiente

### Pré-requisitos

- Git 2.30+
- Python 3.12+
- PostgreSQL 14+
- Redis 6+
- Node.js 18+ (para assets)

### Passo a Passo

```bash
# 1. Fork o repositório no GitHub

# 2. Clone seu fork
git clone https://github.com/SEU_USUARIO/aberto-agora.git
cd aberto-agora

# 3. Adicione o upstream
git remote add upstream https://github.com/ORIGINAL_OWNER/aberto-agora.git

# 4. Crie virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 5. Instale dependências
pip install -r requirements.txt -r requirements-dev.txt

# 6. Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações locais

# 7. Configure banco de dados
# Crie banco PostgreSQL: aberto_agora_dev
# Configure .env com DATABASE_URL

# 8. Execute migrações
python manage.py migrate

# 9. Crie superusuário
python manage.py createsuperuser

# 10. Instale pre-commit hooks
pre-commit install

# 11. Inicie servidor
python manage.py runserver
```

### Verificação

```bash
# Execute testes
pytest

# Verifique formatação
black --check .
isort --check .
flake8 .
mypy .
```

## 📝 Padrões de Código

### Python

- **PEP 8** com linha de 100 caracteres
- **Type hints** obrigatórios em novas funções
- **Docstrings** no estilo Google/NumPy
- **Imports** organizados: stdlib, third-party, local

```python
# Bom
def calculate_total(
    items: list[OrderItem],
    delivery_fee: Decimal,
    discount: Decimal = Decimal("0")
) -> Decimal:
    """Calcula o total do pedido.
    
    Args:
        items: Lista de itens do pedido
        delivery_fee: Taxa de entrega
        discount: Desconto aplicado (padrão: 0)
    
    Returns:
        Total do pedido com taxa e desconto
    """
    subtotal = sum(item.total_price for item in items)
    return subtotal + delivery_fee - discount
```

### Django

- **Models**: Herdar de `TimeStampedUUIDModel` ou `EstablishmentOwnedModel`
- **Views**: Preferir Class-Based Views
- **Forms**: Usar `ModelForm` quando possível
- **Queries**: `select_related`/`prefetch_related` para evitar N+1
- **Migrations**: Nomes descritivos, `--name` explícito

### Templates

- **TailwindCSS** classes utilitárias
- **Componentes** reutilizáveis em `templates/store/partials/`
- **HTMX** para interatividade (evitar JS customizado)
- **Acessibilidade**: labels, aria-*, contraste

### JavaScript (Alpine.js)

- Mínimo necessário
- Preferir `x-data`, `x-show`, `x-on`
- Evitar manipulação direta do DOM

### Git Commits

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
<tipo>[escopo opcional]: <descrição>

[corpo opcional]

[rodapé opcional]
```

**Tipos:**
- `feat`: Nova funcionalidade
- `fix`: Correção de bug
- `docs`: Documentação
- `style`: Formatação (sem mudança de lógica)
- `refactor`: Refatoração
- `perf`: Performance
- `test`: Testes
- `chore`: Manutenção
- `ci`: CI/CD

**Exemplos:**
```
feat(products): adiciona suporte a variações de produto

fix(orders): corrige cálculo de desconto em pedidos WhatsApp

docs(api): atualiza documentação da API de estabelecimentos

refactor(categories): simplifica hierarquia de categorias

test(analytics): adiciona testes para DailyMetrics aggregation
```

## 🔄 Processo de Pull Request

### Antes de Abrir PR

- [ ] Tests passam (`pytest`)
- [ ] Code quality ok (`black`, `isort`, `flake8`, `mypy`)
- [ ] Pre-commit hooks passam
- [ ] Documentação atualizada (se aplicável)
- [ ] Changelog atualizado (se aplicável)

### Template de PR

```markdown
## Descrição
Breve descrição das mudanças.

## Tipo de Mudança
- [ ] Bug fix
- [ ] Nova funcionalidade
- [ ] Breaking change
- [ ] Documentação
- [ ] Refatoração

## Testes
- [ ] Testes unitários adicionados/atualizados
- [ ] Testes de integração (se aplicável)
- [ ] Testes manuais realizados

## Checklist
- [ ] Meu código segue os padrões do projeto
- [ ] Revisei meu próprio código
- [ ] Comentei código complexo
- [ ] Atualizei documentação
- [ ] Não há warnings de lint/type-check
```

### Review Process

1. **Automated checks** devem passar (CI)
2. **Code review** por pelo menos 1 mantenedor
3. **Testes** manuais se necessário
4. **Merge** após aprovação

## 🧪 Testes

### Estrutura

```
apps/
  establishments/
    tests/
      test_models.py
      test_views.py
      test_managers.py
      factories.py
  products/
    tests/
      ...
```

### Factories

Use `factory_boy` para dados de teste:

```python
# factories.py
import factory
from apps.establishments.models import Establishment

class EstablishmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Establishment
    
    name = factory.Sequence(lambda n: f"Estabelecimento {n}")
    slug = factory.LazyAttribute(lambda o: slugify(o.name))
    owner = factory.SubFactory(UserFactory)
    # ...
```

### Executando Testes

```bash
# Todos
pytest

# Com coverage
pytest --cov=apps --cov-report=html

# Específicos
pytest apps/establishments/tests/test_models.py -v

# Paralelo
pytest -n auto

# Com markers
pytest -m "not slow"
pytest -m "integration"
```

### Marcadores de Teste

```python
# conftest.py
pytestmark = [
    pytest.mark.django_db,
]

# Markers customizados
@pytest.mark.slow
def test_heavy_operation():
    ...

@pytest.mark.integration
def test_external_api():
    ...
```

## 📚 Documentação

### Atualizando Docs

- **README.md**: Visão geral, quick start
- **docs/**: Documentação técnica detalhada
- **Docstrings**: Para APIs públicas
- **CHANGELOG.md**: Histórico de versões

### Estilo

- Markdown com headers hierárquicos
- Exemplos de código com syntax highlighting
- Links relativos internos
- Imagens otimizadas

## 🐛 Reportando Bugs

### Antes de Reportar

1. Verifique se já existe issue similar
2. Tente reproduzir na versão mais recente
3. Colete informações relevantes

### Template de Bug Report

```markdown
## Descrição do Bug
Descrição clara e concisa do problema.

## Passos para Reproduzir
1. Vá para '...'
2. Clique em '...'
3. Role até '...'
4. Veja o erro

## Comportamento Esperado
O que deveria acontecer.

## Comportamento Atual
O que acontece de fato.

## Screenshots
Se aplicável, adicione screenshots.

## Ambiente
- OS: [ex: Ubuntu 22.04]
- Browser: [ex: Chrome 120]
- Python: [ex: 3.12.3]
- Django: [ex: 5.0.1]
- Database: [ex: PostgreSQL 16]

## Logs/Traceback
```
Cole aqui qualquer traceback ou log relevante
```

## Contexto Adicional
Qualquer outra informação relevante.
```

## 💡 Sugerindo Funcionalidades

### Template de Feature Request

```markdown
## Problema
Descreva o problema que esta funcionalidade resolve.

## Solução Proposta
Descreva a solução que você gostaria.

## Alternativas Consideradas
Outras soluções que você considerou.

## Contexto Adicional
Mockups, referências, dados de apoio.
```

## 🏷️ Labels de Issues

| Label | Descrição |
|-------|-----------|
| `bug` | Algo não funciona como esperado |
| `enhancement` | Nova funcionalidade ou melhoria |
| `documentation` | Melhoria na documentação |
| `good first issue` | Bom para iniciantes |
| `help wanted` | Precisa de ajuda da comunidade |
| `priority: high` | Prioridade alta |
| `priority: low` | Prioridade baixa |
| `wontfix` | Não será corrigido |
| `duplicate` | Duplicata de outra issue |
| `invalid` | Não é um bug válido |
| `question` | Dúvida/pergunta |

## 📦 Release Process

### Versionamento

Usamos [Semantic Versioning](https://semver.org/):
- `MAJOR.MINOR.PATCH` (ex: 1.2.3)
- `MAJOR`: Breaking changes
- `MINOR`: Novas funcionalidades compatíveis
- `PATCH`: Bug fixes compatíveis

### Changelog

Mantenha `CHANGELOG.md` atualizado:

```markdown
## [1.2.0] - 2026-01-15

### Added
- Nova funcionalidade de relatórios mensais

### Changed
- Melhoria na performance de buscas

### Fixed
- Correção no cálculo de descontos

### Security
- Atualização de dependências vulneráveis
```

## 🙋 Dúvidas?

- Abra uma [Discussion](https://github.com/seu-usuario/aberto-agora/discussions)
- Entre no [Discord/Slack] da comunidade
- Email: contribuidores@abertoagora.com.br

---

**Obrigado por contribuir!** 🙏

Cada contribuição, por menor que seja, ajuda a tornar o Aberto Agora melhor para todos.