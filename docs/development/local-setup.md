# Desenvolvimento local

> Este documento descreve os comandos canônicos e o estado conhecido do ambiente. A confirmação de GitHub Actions aprovado foi fornecida pelo mantenedor após a estabilização; não foi possível consultar independentemente a execução remota nesta tarefa por indisponibilidade de DNS. Nenhum teste de aplicação foi executado durante a preparação documental V1.2.

## Analytics legado (Streamlit)

```powershell
cd apps/analytics-legacy
uv lock --check
uv sync --frozen --all-groups
uv run --frozen streamlit run app.py
uv run --frozen pytest ../../tests/analytics -q
uv run --frozen ruff check . ../../tests/analytics
uv run --frozen mypy domain application contracts
uv run --frozen pip-audit
```

O Analytics é um projeto `uv` independente, com `pyproject.toml` e `uv.lock` próprios. A decisão de produto é mantê-lo em Streamlit durante a migração gradual de funcionalidades e gráficos para React, reaproveitando lógica útil. Relatórios históricos de Fase 0 registram 440 testes aprovados em uma baseline anterior; a confirmação posterior do mantenedor de que a estabilização foi validada e o GitHub Actions passou é mais recente. Não atribuir esses resultados a um novo teste executado nesta preparação documental.

## API e worker

```powershell
cd apps/api
uv lock --check
uv sync --frozen --all-groups
uv run --frozen pytest ../../tests/api -q
uv run --frozen alembic -c alembic.ini heads
uv run --frozen alembic -c alembic.ini history
uv run --frozen python -m compileall -q vulpes_work migrations ../../tests/api
```

A API é um projeto `uv` independente. Os arquivos de migration observados no ZIP são `0001_phase1_initial.py` e `0002_evidence_scanning_retention.py` (revision `0002_evidence_retention`). A inspeção documental não executou Alembic nem abriu banco real. Nenhuma migration foi criada, alterada ou executada nesta tarefa.

## Frontend React/Vite

```powershell
cd apps/web
npm ci
npm run build
```

`package-lock.json` está versionado. A confirmação mais recente do mantenedor informa que a estabilização e o GitHub Actions passaram; não há evidência independente de execução acessível nesta sessão. Reproduza os comandos no ambiente local antes de qualquer alteração funcional subsequente.

## Docker Compose

Valide interpolação, caminhos e builds a partir da raiz:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

`.env.example` contém somente placeholders e serve para interpolação/build; não execute `up` com esses valores. Para executar serviços, crie `.env` local e substitua todos os valores obrigatórios por segredos fortes e exclusivos. Mantenha `.env` fora do Git.

O Compose atual declara oito serviços: `app`, `db`, `migrate`, `clamav`, `api`, `worker`, `backup` e `web`. A confirmação do mantenedor sobre estabilização/CI não deve ser confundida com prova de operação ponta a ponta dos oito serviços simultaneamente.

## Spike RLS isolada

A prova usa PostgreSQL descartável e dependências do projeto API; não possui manifest Python separado.

```powershell
# Na raiz do repositório
docker compose -f spikes/rls/compose.yaml up -d --wait --wait-timeout 90

$env:RLS_ADMIN_DATABASE_URL = 'postgresql+psycopg://rls_admin:spike_admin_password@localhost:55432/rls_demo'
$env:RLS_APP_DATABASE_URL = 'postgresql+psycopg://rls_app:rls_spike_only_password@localhost:55432/rls_demo'

uv run --project apps/api --frozen pytest -c apps/api/pyproject.toml spikes/rls/tests -m spike -q

docker compose -f spikes/rls/compose.yaml down -v
```

A documentação histórica registra 6/6 testes aprovados na spike. Isso não integra RLS ao runtime nem aprova a política de isolamento multi-projeto da Fase 1. A estratégia final deve ser escolhida em ADR com evidência no runtime; não afirmar proteção por RLS somente pela existência da spike.

## Segurança e Gitleaks

Para examinar a working tree e todo o histórico Git disponível localmente:

```powershell
gitleaks detect --source . --log-opts="--all" --redact --no-color --exit-code 1
```

O workflow `.github/workflows/ci.yml` contém jobs de Analytics (Python 3.12 e 3.13), API/worker, Web e Gitleaks. A aprovação atual do GitHub Actions foi confirmada pelo mantenedor; não foram fornecidos SHA específico, URL ou logs consultáveis nesta sessão. O `.gitleaksignore` contém exceções históricas específicas e não desativa globalmente regras.

## Dependências e manifests

- Analytics: `apps/analytics-legacy/pyproject.toml` + `uv.lock`.
- API/worker: `apps/api/pyproject.toml` + `uv.lock`.
- Web: `apps/web/package.json` + `package-lock.json`.

Os antigos `requirements*.txt` da raiz foram removidos em etapa anterior após busca de consumidores. Não reintroduzir manifests redundantes sem justificativa e consumidor comprovado.

## Contexto Git do ZIP recebido

- Branch: `chore/phase-0-restructure`.
- HEAD: `708d09e47b983f70176e1d86a935897f10f0c95a`.
- Upstream local: `origin/chore/phase-0-restructure`.
- Relação local: 0 commits à frente e 0 atrás.
- Working tree inicial: limpa.
- A consulta ao remoto falhou por DNS nesta sessão; o estado do GitHub foi confirmado pelo mantenedor, não consultado independentemente aqui.

## Limites da Pré-Fase 1 V1.2

A preparação atual alterou documentação apenas. Não foram executados testes de aplicação, build Web, Docker, migrations, Gitleaks ou chamadas externas. Nenhuma funcionalidade, modelo ORM, migration, endpoint ou tela foi implementada/alterada.
