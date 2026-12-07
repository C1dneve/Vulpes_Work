# Vulpeswork

Plataforma para centralizar o trabalho de equipes de desenvolvimento. A visão, o escopo funcional, a identidade visual e o roadmap aprovados estão definidos no [Planejamento V1.1](docs/DOCUMENTO_GERAL.md), que permanece como fonte normativa do produto.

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
| [`docs/DOCUMENTO_GERAL.md`](docs/DOCUMENTO_GERAL.md) | Planejamento V1.1 e fonte normativa do produto. |
| [`docs/architecture/to-be.md`](docs/architecture/to-be.md) | Arquitetura efetiva após a reorganização. |
| [`docs/development/local-setup.md`](docs/development/local-setup.md) | Ambientes uv independentes, npm, testes, RLS e segurança. |
| [`docs/development/analytics-migration-reference.md`](docs/development/analytics-migration-reference.md) | Referência para migração gradual do Analytics. |
| [`docs/operations/docker-compose.md`](docs/operations/docker-compose.md) | Serviços, containers, banco, migrations, ClamAV e backup. |
| [`docs/references/identidade-visual/`](docs/references/identidade-visual/) | Referências visuais aprovadas. |

Relatórios internos e histórico detalhado da Fase 0 permanecem na cópia de trabalho local, ignorados pelo Git conforme `.gitignore`. O backlog técnico preparatório da Fase 1 é mantido localmente; a abertura da fase depende da validação final da baseline e da aprovação do mantenedor.

## Regras de governança aprovadas para a Fase 1

- Cada projeto terá exatamente um Master ativo; não haverá Masters simultâneos.
- Somente o Master administra membros, convites, composição de times e atribuições de papel.
- PO não administra membros e não executa/revisa tarefas de desenvolvimento; pode editar tickets e manter documentação do projeto conforme o Planejamento.
- Master não executa tarefas de desenvolvimento nem faz revisão técnica; realiza a aprovação final.
- Devs podem revisar tarefas de qualquer time quando designados, mas nunca o próprio trabalho.
- A transferência de Master é permitida, auditada e deve preservar exatamente um Master ativo.
- Convidados externos recebem permissões específicas e limitadas; a matriz detalhada será especificada na Fase 1.

A quantidade máxima de pessoas com papel PO ainda não foi definida. Consulte a seção 22.1 do Planejamento V1.1 para os detalhes que permanecem em aberto.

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

## Estado do projeto

A reorganização estrutural da Fase 0 estabeleceu a arquitetura Modular Monolith + MVC adaptado + Feature-First. A estabilização pré-Fase 1 refinou a composição dos adaptadores Jira/GitHub, a organização de componentes React e os tokens do tema escuro. O Analytics permanece independente em Streamlit durante a migração gradual de suas funcionalidades para React.

Antes de iniciar a Fase 1, valide o snapshot de trabalho completo com os comandos deste README e de `docs/development/local-setup.md`, incluindo testes Analytics e API, build e testes Web, Compose/Docker e varredura de segredos. Não trate resultados de checkpoints anteriores como validação automática de alterações posteriores.

O Planejamento V1.1 em `docs/DOCUMENTO_GERAL.md` é a fonte normativa do produto. A Fase 1 deverá implementar a fundação multi-projeto respeitando as regras de governança aprovadas em 07/12/2026. Relatórios locais da Fase 0 e detalhes do snapshot de trabalho não são versionados; permanecem na cópia de desenvolvimento conforme `.gitignore`.
