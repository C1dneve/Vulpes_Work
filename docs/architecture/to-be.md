# Arquitetura reorganizada — estado efetivo

**Data da verificação:** 05/12/2026  
**Arquitetura aprovada:** Modular Monolith + MVC adaptado + Feature-First.  
**Situação:** separação estrutural aplicada; locks e sync dos dois projetos Python, suíte Analytics (440/440), suíte API (32/32), Ruff, mypy, pip-audit, build React, configuração Compose e seis imagens Docker foram validados pelo mantenedor. A spike RLS passou (6/6) em PostgreSQL descartável pelo ambiente API. Permanecem pendentes somente o workflow remoto CI e o checkpoint Git local com identidade real do mantenedor; os quatro manifests requirements da raiz aguardam CI para remoção condicionada.

## Árvore efetiva

```text
Vulpeswork/
├── apps/
│   ├── analytics-legacy/
│   │   ├── application/ contracts/ domain/ services/ views/ tools/ assets/
│   │   ├── app.py
│   │   ├── pyproject.toml
│   │   └── uv.lock
│   ├── api/
│   │   ├── migrations/ versions/
│   │   ├── pyproject.toml
│   │   ├── alembic.ini
│   │   └── vulpes_work/
│   │       ├── api/                 # app, dependencies, middleware e helpers HTTP
│   │       ├── core/                # config, DB, authz, errors, security e model registry
│   │       ├── domain/              # políticas puras, sem persistência ou HTTP
│   │       ├── modules/
│   │       │   ├── identity/       # router, schemas, service, repository e models
│   │       │   ├── workspace/      # router, schemas, service, repository e models
│   │       │   ├── work/           # router, schemas, service, repository e models
│   │       │   ├── reviews/        # router, schemas, service, repository e models
│   │       │   ├── integrations/   # router, schemas, service, repository, ports, adapters
│   │       │   ├── governance/     # router, service, repository, audit, retention e models
│   │       │   └── system/         # router, service, repository, worker_service e models
│   │       ├── services/           # adaptadores transversais: file_security, mail e oidc
│   │       └── worker.py           # runner do processo; delega para WorkerService
│   └── web/
│       ├── package.json
│       └── src/
│           ├── app/
│           ├── features/           # auth, bootstrap e dashboard
│           └── shared/             # api, components e styles/tokens/reset/global
├── infrastructure/
│   ├── docker/                     # quatro Dockerfiles: Analytics, API, Web e backup
│   ├── database/init/
│   └── backup/
├── tests/
│   ├── conftest.py                 # escopo global leve
│   ├── analytics/                  # conftest e fakes do Analytics
│   └── api/                        # conftest e testes da API
├── spikes/rls/                     # experimento isolado
├── docs/
└── compose.yaml                    # oito serviços
```

Não foram criados microserviços, módulos vazios para capacidades futuras nem `packages/shared/`. Não foi criado `modules/files/`: as operações de arquivo verificadas nesta baseline pertencem ao fluxo de evidências da feature `work`; `services/file_security` permanece como adaptador transversal de filesystem/ClamAV.

## Backend

### Fronteiras

- **Routers:** sete routers em `modules/<feature>/router.py` recebem parâmetros/schemas, aplicam dependências HTTP, chamam Services e convertem respostas. Varredura estática não encontrou operações SQLAlchemy (`execute`, `scalar`, `scalars`, `get`, `add`, `delete`, `commit` etc.) nos routers.
- **Services:** sete módulos possuem serviços por capacidade. Casos de uso, autorização, regras, coordenação de integrações e limites transacionais ficam na camada de aplicação.
- **Repositories:** encapsulam consultas/persistência por capacidade. Nenhum `commit()`/`rollback()` foi encontrado nos repositories; os Services/WorkerService controlam as transações.
- **Autorização:** `domain/permissions.py` contém políticas puras. `core/authorization_repository.py` carrega fatos e `core/authorization.py` combina fatos e políticas; Services não importam mais helpers de `api/`.
- **Models ORM:** 36 classes distribuídas pelos sete módulos. `core/model_registry.py` importa os módulos ORM antes da inspeção de metadata pelo Alembic.
- **Integrações:** `ports.py` declara os contratos; `adapters/fakes.py` contém somente fakes. `VULPES_FAKE_INTEGRATIONS` é opt-in (padrão `false`), e a configuração de produção rejeita `true`. O Compose define explicitamente `false`; nenhum adapter real Jira/GitHub foi inventado.
- **Worker:** `worker.py` é o runner; `modules/system/worker_service.py` coordena scheduling, outbox, locking e estados de jobs. Os fluxos de Jira, evidências e retenção delegam aos Services de `integrations`, `work` e `governance`, respectivamente. O worker não importa routers/controllers.
- **Serviços transversais preservados:** `services/file_security.py`, `services/mail.py` e `services/oidc.py` são adaptadores/integrações reutilizados; não são cópias da antiga camada de persistência. Os antigos `services/audit.py`, `services/outbox.py` e `services/retention.py` foram removidos após migração dos consumidores para `modules/governance` e `modules/system`.

### Compatibilidade verificada

- 78 operações HTTP presentes após a reorganização.
- 36 tabelas e 36 mappers ORM carregados.
- Comparação anterior do metadata do ZIP de entrada e do estado reorganizado: nenhuma diferença em colunas, tipos, nulabilidade, defaults, FKs, constraints ou índices.
- Migrations preservadas; somente o import do registry na revision inicial foi atualizado na etapa anterior. Nenhuma migration semântica nova foi criada.

## Frontend

- `app/` contém composição e configuração de aplicação.
- `features/auth`, `features/bootstrap` e `features/dashboard` contêm páginas e componentes exclusivos.
- `shared/api`, `shared/components` e `shared/styles` contêm infraestrutura realmente compartilhada.
- `tokens.css`, `reset.css` e `global.css` fornecem tema escuro-base com `#09171F`, `#CEA17A` e `#3E4E5A`; o alternador claro/escuro foi removido. As telas não foram redesenhadas integralmente.
- O mantenedor executou `npm ci` e `npm run build` após remover o bloco CSS órfão; TypeScript e Vite concluíram sem aviso CSS. O npm reportou zero vulnerabilidades e um aviso não fatal da política `allow-scripts` para o postinstall do esbuild.

## Testes e isolamento

- `tests/conftest.py` não carrega dependências específicas das aplicações.
- `tests/api/conftest.py` injeta somente a raiz da API.
- `tests/analytics/conftest.py` injeta somente a raiz do Analytics e guarda suas fixtures/fakes.
- API: **32/32 testes passaram** no Windows após tornar a verificação de modo POSIX `0600`/`0700` condicional à plataforma.
- Analytics: **440/440 testes passaram** no ambiente Windows com Streamlit instalado; a execução reportou 1.605 avisos de depreciação ligados à unidade genérica de `numpy.timedelta64`/`pandas.Timedelta`. Nenhum teste foi excluído.

## Dependências e infraestrutura

- Analytics e API continuam projetos uv independentes, sem unificar as restrições incompatíveis de Pillow.
- `apps/analytics-legacy/uv.lock` e `apps/api/uv.lock` existem; o mantenedor executou `uv sync --frozen --all-groups` com sucesso nos dois projetos independentes.
- `apps/web/package-lock.json` existe; `npm ci` e `npm run build` passaram sem aviso CSS.
- Os Dockerfiles de API e Web e o CI foram atualizados para consumir `uv.lock`/`package-lock.json`; Dependabot monitora os dois projetos uv e o projeto npm separadamente.
- Os seis alvos Docker Compose (`app`, `api`, `migrate`, `worker`, `backup`, `web`) foram construídos com sucesso a partir da raiz usando `.env.example` apenas para interpolação/build. Os oito serviços Compose continuam declarados; `db` e `clamav` usam imagens upstream.
- Os quatro manifests requirements da raiz permanecem transitórios até o workflow CI remoto passar. Não são mais referenciados pelos Dockerfiles/CI atualizados.
- A spike RLS passou pelo ambiente API em PostgreSQL descartável (6 testes); `spikes/rls/requirements-spike.txt` foi removido porque SQLAlchemy/psycopg/pytest já estão cobertos pelo projeto API. O comando documentado usa `-c apps/api/pyproject.toml` para carregar o marcador `spike` sem warning.
- Gitleaks foi executado pelo mantenedor com `--log-opts="--all"` em validação anterior; nove commits e aproximadamente 3,67 MB examinados, sem vazamentos.
- Analytics: `mypy domain application contracts` passou sem issues em 20 arquivos; `pip-audit` não encontrou vulnerabilidades.
- Ruff Analytics passou após a reorganização dos imports: `All checks passed!`.

## Gates para liberar a Fase 1

1. Reexecutar `uv run --frozen ruff check . ../../tests/analytics` e confirmar zero erros após a reorganização dos imports.
2. **Concluído:** spike RLS executada pelo ambiente API em PostgreSQL descartável (6 passed); manifest isolado redundante removido.
3. Executar o workflow remoto GitHub Actions e confirmar os jobs Analytics, API, Web e Gitleaks.
4. Após o CI passar, remover os quatro manifests requirements transitórios da raiz se a busca final não encontrar consumidores externos.
5. Configurar `user.name`/`user.email`, revisar a lista staged e criar o checkpoint local na branch `chore/phase-0-restructure`; não fazer push nesta etapa.

Resultados já confirmados pelo mantenedor: Analytics 440/440; API 32/32; frontend build limpo; Compose config e seis imagens Docker construídas; mypy e pip-audit aprovados. Nenhuma decisão de produto/arquitetura está pendente.
