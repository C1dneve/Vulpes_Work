# Desenvolvimento local

Este guia descreve os manifests e comandos canônicos do monorepo. Analytics e API são projetos Python independentes gerenciados por `uv`; Web é gerenciado por `npm`. A configuração local real do Analytics não deve ser versionada.

## Analytics legado (Streamlit)

Antes de executar pelo Docker Compose, crie a configuração local a partir do exemplo:

```powershell
Copy-Item apps/analytics-legacy/config.example.json apps/analytics-legacy/config.json
```

Edite `config.json` com os dados reais do ambiente. O arquivo real é ignorado pelo Git; `config.example.json` é o template versionado. Não inclua tokens, credenciais ou mapeamentos particulares no exemplo.

Para executar diretamente no host, a aplicação tolera a ausência de `config.json` e apresenta aviso/valores padrão; para executar o serviço Analytics pelo Compose, o arquivo local precisa existir porque o bind mount usa `create_host_path: false` e é somente leitura no container.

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

O Analytics é independente e permanece em Streamlit durante a migração gradual de funcionalidades e gráficos para React.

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

A API é um projeto `uv` independente. O histórico observado contém `0001_phase1_initial.py` e `0002_evidence_scanning_retention.py` (revision `0002_evidence_retention`). A migration inicial usa o registry ORM atual dinamicamente; antes de alterar os models na Fase 1, congelar e testar explicitamente o schema legado e a estratégia de upgrade. Não reescrever migrations por conveniência.

## Frontend React/Vite

```powershell
cd apps/web
npm ci
npm run build
```

`package-lock.json` é o lockfile versionado; usar `npm ci` para instalação reproduzível.

## Docker Compose

Execute a partir da raiz. `.env.example` contém placeholders e serve para interpolação/configuração, não para inicializar um ambiente operacional.

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Para iniciar serviços, crie `.env` a partir de `.env.example` e troque todos os valores obrigatórios por segredos fortes e exclusivos. Nunca versione `.env` real. Para Analytics pelo Compose, crie também `apps/analytics-legacy/config.json` a partir de `config.example.json`.

O Compose declara oito serviços no profile padrão (`app`, `db`, `migrate`, `clamav`, `api`, `worker`, `backup` e `web`) e um serviço adicional opcional Mailpit no profile `dev-mail`. Consulte [Docker Compose e Mailpit](../operations/docker-compose.md). Os volumes de dados são locais ao projeto e não devem ser removidos por limpeza genérica. Nesta preparação, nenhum volume Docker foi removido.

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

A spike não integra RLS ao runtime nem aprova a estratégia de isolamento da Fase 1. A estratégia deve ser decidida em ADR e testada no runtime real.

## Segurança e Gitleaks

```powershell
gitleaks detect --source . --log-opts="--all" --redact --no-color --exit-code 1
```

O `.gitleaksignore` possui exceções históricas específicas; não é substituto da varredura. Uma análise do histórico local não elimina a necessidade de proteger credenciais reais e revisar segredos em commits históricos.

## Dependências

- Analytics: `apps/analytics-legacy/pyproject.toml` + `uv.lock`.
- API/worker: `apps/api/pyproject.toml` + `uv.lock`.
- Web: `apps/web/package.json` + `package-lock.json`.

Não reintroduzir `requirements*.txt` redundantes na raiz. Não centralizar artificialmente os lockfiles entre aplicações independentes.

## Git e artefatos locais

- `AGENTS.md` fica somente na cópia local e é excluído via `.git/info/exclude`, não pelo `.gitignore` compartilhado.
- `apps/analytics-legacy/config.json` é local/ignorado; `config.example.json` deve ser versionado.
- `docs/fase-0/` e `docs/archive/` são preservados localmente e ignorados pelo Git.
- `.env`, caches, ambientes virtuais e relatórios temporários são locais.
- A Fase 1 foi autorizada em 17/12/2026. M1 está em execução: M1.0 foi validado localmente pelo mantenedor e M1.1 (modelo físico de identidade e backfill) está implementado na cópia de trabalho, com validação PostgreSQL específica ainda a ser executada pelo mantenedor. O CI completo é checkpoint de encerramento da Fase 1, não gate entre milestones. Os relatórios internos da Pré-Fase 1 permanecem fora da documentação publicada.
