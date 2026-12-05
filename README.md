# Vulpeswork

Plataforma para centralizar o trabalho de equipes de desenvolvimento. A visão, o escopo funcional, a identidade visual e o roadmap aprovados estão definidos no [Planejamento V1.0](docs/DOCUMENTO_GERAL.md), que permanece como principal fonte de referência. Esta etapa trata apenas da organização estrutural e documental; não inicia a Fase 1 nem implementa funcionalidades novas.

## Arquitetura do repositório

| Caminho | Responsabilidade |
|---|---|
| `apps/analytics-legacy/` | Development Analytics em Streamlit, isolado durante a migração gradual. |
| `apps/api/` | FastAPI, domínio, serviços, worker e histórico Alembic. O pacote mantém o nome `vulpes_work`. |
| `apps/web/` | Frontend React, TypeScript e Vite. |
| `infrastructure/docker/` | Dockerfiles de Analytics, API/worker/migrations, web e backup. |
| `infrastructure/database/init/` | Inicialização do PostgreSQL. |
| `infrastructure/backup/` | Rotina operacional de backup. |
| `tests/analytics/` e `tests/api/` | Suítes separadas por aplicação. |
| `spikes/rls/` | Prova de conceito isolada, incluindo suas próprias dependências. |
| `docs/` | Documentação de produto, arquitetura atual de destino, desenvolvimento, operação e identidade visual. |
| `compose.yaml` | Ponto de entrada dos oito serviços Docker Compose. |

Não foi criado `packages/`: o inventário não demonstrou uma biblioteca compartilhada que justificasse essa abstração.

## Documentação versionada

| Documento | Finalidade |
|---|---|
| [`docs/DOCUMENTO_GERAL.md`](docs/DOCUMENTO_GERAL.md) | Planejamento V1.0 e fonte normativa do produto. |
| [`docs/architecture/to-be.md`](docs/architecture/to-be.md) | Arquitetura estrutural resultante da reorganização. |
| [`docs/development/local-setup.md`](docs/development/local-setup.md) | Preparação e execução dos ambientes locais por aplicação. |
| [`docs/development/analytics-migration-reference.md`](docs/development/analytics-migration-reference.md) | Referência técnica para a migração gradual do Analytics. |
| [`docs/operations/docker-compose.md`](docs/operations/docker-compose.md) | Serviços, containers, banco, migrations e backup. |
| [`docs/references/identidade-visual/`](docs/references/identidade-visual/) | Referências visuais aprovadas. |

Os inventários e manifestos internos da Fase 0, os documentos históricos e a descrição da arquitetura anterior permanecem na cópia local de trabalho, mas não fazem parte da documentação publicada no repositório. O backlog da Fase 1 também permanece local e preservado; sua existência não autoriza iniciar a fase.

## Desenvolvimento local

### Development Analytics (Streamlit)

```bash
cd apps/analytics-legacy
uv sync --frozen --all-groups
uv run streamlit run app.py
```

Para executar os testes do Analytics:

```bash
uv run pytest ../../tests/analytics -q
```

A aplicação usa `.env`, `config.json` e `.streamlit/` em `apps/analytics-legacy/` na execução local. Copie `../../.env.example` para `.env` a partir desse diretório quando necessário. No Compose, o `.env` da raiz é carregado e montado no container. Preencha segredos apenas localmente.

### API e worker

```bash
cd apps/api
uv lock --check
uv sync --frozen --all-groups
uv run --frozen pytest ../../tests/api -q
uv run --frozen alembic -c alembic.ini heads
```

A API possui `pyproject.toml` e `uv.lock` próprios. O mantenedor confirmou `uv lock --check`, `uv sync --frozen --all-groups`, Alembic `heads/history` e a suíte completa: **32/32 testes aprovados**. A verificação estrita dos modos POSIX `0600`/`0700` é aplicada em POSIX; no Windows, o teste valida criação e isolamento do caminho sem interpretar `st_mode` sintético do NTFS como ACL.

### Frontend web

```bash
cd apps/web
npm ci
npm run build
```

`package-lock.json` foi gerado; `npm ci` e `npm run build` passaram novamente no ambiente do mantenedor. O build atualizou TypeScript e Vite sem avisos CSS. O npm reportou zero vulnerabilidades no audit; permanece um aviso de política `allow-scripts` referente ao postinstall de esbuild.

### Docker Compose

Na raiz do repositório, valide os caminhos e builds usando os placeholders do exemplo, sem criar ou expor segredos:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Não execute `up` com `.env.example`. Para iniciar os serviços, crie `.env` local a partir do exemplo e substitua os valores obrigatórios por segredos fortes. Os oito serviços preservados são `app`, `db`, `migrate`, `clamav`, `api`, `worker`, `backup` e `web`.

## Estratégia de dependências Python

Analytics e API são projetos uv independentes, cada qual com seu `pyproject.toml`, ambiente e lockfile próprios; as restrições incompatíveis de Pillow permanecem separadas (`Pillow==13.0.0` no Analytics e `Pillow>=11,<13` na API). O mantenedor confirmou `uv sync --frozen --all-groups` nos dois ambientes. O frontend possui `package-lock.json` e `npm ci` passou. Dockerfiles e CI agora consomem os lockfiles (`uv sync --frozen` e `npm ci`). Os manifests requirements antigos permanecem apenas como arquivos transitórios: os builds Docker já passaram, mas o workflow remoto do GitHub Actions ainda não foi executado. A remoção fica condicionada à validação do CI e à execução da spike RLS pelo ambiente API.


## Regras de preservação

1. Use `docs/DOCUMENTO_GERAL.md` como fonte normativa do produto.
2. Preserve alterações locais, arquivos internos, testes, fixtures, migrations e a prova de conceito RLS.
3. Não descarte arquivos por estarem ignorados pelo Git; ignore significa apenas que não serão publicados.
4. Não use `git reset --hard`, `git clean` ou restaurações destrutivas para descartar trabalho.
5. Não inicie a Fase 1 nem implemente funcionalidades fora desta reorganização.
6. Não altere migrations ou restrições de dependências sem justificativa técnica e testes.

## Identidade visual

Tema escuro como padrão; raposa natural e orgânica como elemento central; lua complementar e seletiva; efeitos luminosos discretos. Paleta-base aprovada: `#09171F`, `#CEA17A` e `#3E4E5A`. As referências originais estão em [`docs/references/identidade-visual/`](docs/references/identidade-visual/).

## Estado da reestruturação arquitetural — 05/12/2026

A estrutura Modular Monolith + MVC adaptado + Feature-First foi aplicada: Controllers delegam para Services, consultas/persistência ficam em Repositories, os 36 Models ORM pertencem aos módulos, o worker usa casos de uso das features e as políticas de autorização são independentes da camada HTTP. O frontend está organizado por `app/`, `features/` e `shared/`, com tokens de tema escuro. O Analytics continua independente em Streamlit.

Validações do mantenedor em 05/12/2026: Analytics **440/440 testes aprovados** (1.605 avisos de depreciação); API **32/32 aprovados**; Alembic reconheceu `0002_evidence_retention` como head; frontend `npm ci` e `npm run build` passaram sem o aviso CSS anterior; `docker compose --env-file .env.example config --quiet` passou e os seis alvos de imagem (`app`, `api`, `migrate`, `worker`, `backup`, `web`) foram construídos com sucesso. `mypy` passou sem issues em 20 arquivos e `pip-audit` não encontrou vulnerabilidades. A primeira chamada Docker feita dentro de `apps/web` falhou porque o caminho relativo `.env.example` não existia ali; a repetição a partir da raiz passou.

O Ruff havia apontado 13 erros `I001` de ordenação de imports em testes do Analytics. As reorganizações sugeridas foram aplicadas sem alterar lógica; a reexecução do Ruff ainda precisa ser confirmada. Gitleaks examinou nove commits em execução anterior e não encontrou vazamentos.

**A Fase 1 ainda não está liberada:** falta confirmar Ruff sem erros, executar a spike RLS com PostgreSQL descartável pelo ambiente API, executar o workflow remoto do GitHub Actions e, após esses gates, remover os manifests requirements transitórios. O Git não recebeu commit porque `user.name` e `user.email` não estão configurados nesta cópia. Consulte [`docs/architecture/to-be.md`](docs/architecture/to-be.md), [`docs/development/local-setup.md`](docs/development/local-setup.md) e o relatório local em `docs/fase-0/`.
