# Vulpeswork

Plataforma para centralizar o trabalho de equipes de desenvolvimento. A visão, o escopo funcional, a identidade visual e o roadmap aprovados estão definidos no [Planejamento V1.0](docs/DOCUMENTO_GERAL.md), que permanece como fonte normativa do produto.

A reorganização da Fase 0 estabelece a baseline estrutural para a Fase 1. Não implementa funcionalidades novas do produto.

## Arquitetura do repositório

| Caminho | Responsabilidade |
|---|---|
| `apps/analytics-legacy/` | Development Analytics em Streamlit, mantido como aplicação independente durante a migração gradual. |
| `apps/api/` | FastAPI, domínio, módulos funcionais, Services, Repositories, worker e migrations Alembic. |
| `apps/web/` | Frontend React, TypeScript e Vite. |
| `infrastructure/docker/` | Dockerfiles de Analytics, API/worker/migrations, Web e backup. |
| `infrastructure/database/init/` | Inicialização do PostgreSQL. |
| `infrastructure/backup/` | Rotina operacional de backup. |
| `tests/analytics/` e `tests/api/` | Suítes e fixtures isoladas por aplicação. |
| `spikes/rls/` | Prova de conceito RLS isolada; reutiliza dependências do projeto uv da API. |
| `docs/` | Documentação de produto, arquitetura, desenvolvimento, operação e identidade visual. |
| `compose.yaml` | Ponto de entrada dos oito serviços Docker Compose. |

Não foi criado `packages/`: o inventário não demonstrou uma biblioteca compartilhada que justificasse essa abstração. Também não foram criados módulos vazios para funcionalidades futuras.

## Documentação ativa

| Documento | Finalidade |
|---|---|
| [`docs/DOCUMENTO_GERAL.md`](docs/DOCUMENTO_GERAL.md) | Planejamento V1.0 e fonte normativa do produto. |
| [`docs/architecture/to-be.md`](docs/architecture/to-be.md) | Arquitetura efetiva após a reorganização. |
| [`docs/development/local-setup.md`](docs/development/local-setup.md) | Ambientes uv independentes, npm, testes, RLS e segurança. |
| [`docs/development/analytics-migration-reference.md`](docs/development/analytics-migration-reference.md) | Referência para migração gradual do Analytics. |
| [`docs/operations/docker-compose.md`](docs/operations/docker-compose.md) | Serviços, containers, banco, migrations, ClamAV e backup. |
| [`docs/references/identidade-visual/`](docs/references/identidade-visual/) | Referências visuais aprovadas. |

Relatórios internos e histórico detalhado da Fase 0 permanecem na cópia de trabalho local, ignorados pelo Git conforme `.gitignore`. O backlog técnico da Fase 1 permanece preparatório e não autoriza iniciar a fase sem aprovação do mantenedor.

## Desenvolvimento local

### Development Analytics (Streamlit)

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

### API e worker

```powershell
cd apps/api
uv lock --check
uv sync --frozen --all-groups
uv run --frozen pytest ../../tests/api -q
uv run --frozen alembic -c alembic.ini heads
uv run --frozen alembic -c alembic.ini history
```

### Frontend Web

```powershell
cd apps/web
npm ci
npm run build
```

### Docker Compose

Execute a partir da raiz. `.env.example` contém placeholders e serve somente para validar interpolação/configuração e construir imagens; não use esses valores para iniciar serviços:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Para executar a aplicação, crie `.env` local a partir do exemplo e substitua os valores obrigatórios por segredos fortes e exclusivos. Nunca versione `.env` real.

### Spike RLS isolada

A prova usa PostgreSQL descartável e o ambiente uv da API. Instruções completas estão em [`spikes/rls/README.md`](spikes/rls/README.md). A prova passou com **6/6 testes**; ela não integra RLS ao runtime do produto nem aprova, por si só, a estratégia de tenancy da Fase 1.

### Gitleaks

Para reproduzir a varredura local do histórico completo disponível:

```powershell
gitleaks detect --source . --log-opts="--all" --redact --no-color --exit-code 1
```

As exceções no `.gitleaksignore` são fingerprints específicos e documentados. A regra `generic-api-key` permanece ativa para outros arquivos e ocorrências.

## Dependências

Analytics e API são dois projetos uv independentes, cada qual com `pyproject.toml` e `uv.lock` próprios. As restrições incompatíveis de Pillow permanecem separadas (`Pillow==13.0.0` no Analytics e `Pillow>=11,<13` na API). O frontend mantém `package.json` e `package-lock.json` e usa `npm ci`.

Os quatro manifests `requirements*.txt` que existiam na raiz foram removidos após confirmar que não tinham consumidores no código, scripts, Docker, Compose ou CI; suas dependências são declaradas nos projetos uv apropriados. `spikes/rls/requirements-spike.txt` também foi removido porque SQLAlchemy, psycopg e pytest são fornecidos pelo projeto API.

## Identidade visual

Tema escuro como padrão; raposa natural e orgânica como elemento central; lua complementar e seletiva; efeitos luminosos discretos. Paleta-base aprovada: `#09171F`, `#CEA17A` e `#3E4E5A`. As referências originais estão em [`docs/references/identidade-visual/`](docs/references/identidade-visual/).

## Encerramento da Fase 0 — 06/12/2026

A baseline de arquitetura e qualidade foi concluída. O backend está organizado como Modular Monolith + MVC adaptado + Feature-First, com Controllers HTTP, Services, Repositories e 36 Models ORM distribuídos pelos módulos. O worker utiliza o `WorkerService`; fakes Jira/GitHub são opt-in e não são usados silenciosamente em produção. O frontend usa `app/`, `features/` e `shared/`, com tokens de tema escuro. O Analytics permanece independente em Streamlit.

Validações confirmadas pelo mantenedor no checkpoint de código: Analytics **440/440**; API **32/32**; Ruff, mypy e pip-audit aprovados; `npm ci` e build React aprovados; Compose configurado; seis imagens Docker construídas; Alembic reconhece `0002_evidence_retention` como head; spike RLS **6/6** em PostgreSQL descartável; Gitleaks sem achados locais após triagem dos falsos positivos; CI remoto do GitHub Actions aprovado pelo mantenedor.

A inspeção do histórico classificou as dez exceções antigas `sourcegraph-access-token` como falsos positivos: todas correspondem a linhas de metadados Git `index <blob>..<blob> 100644` no patch histórico `Vulpes_Hub-revisao.patch`, não a tokens. Os dois achados `generic-api-key` foram placeholders/fixtures de teste e têm exceções globais limitadas por arquivo, regra e linha. Nenhum segredo real foi identificado nessas ocorrências.

O checkpoint de código recebido estava na branch `chore/phase-0-restructure`, commit `1c0f943`, sincronizado com `origin/chore/phase-0-restructure`. A limpeza final foi registrada no commit local `chore(phase-0): remove legacy requirements and finalize docs`, na mesma branch, um commit à frente de `origin`; não foi feito push automático. O workflow verde informado pelo mantenedor corresponde ao checkpoint anterior; o commit de limpeza contém apenas documentação, allowlist comentada e exclusão de manifests sem consumidores e deverá ser publicado para a confirmação final do CI. A Fase 1 depende de aprovação explícita e da resolução de seus próprios gates de produto descritos no Planejamento V1.0.
