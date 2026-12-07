# Arquitetura técnica atual — baseline pós-Fase 0 / pré-Fase 1

**Data da atualização documental:** 07/12/2026
**Arquitetura aprovada:** Modular Monolith + MVC adaptado + Feature-First.
**Estado:** reorganização estrutural da Fase 0 concluída. A estabilização pré-Fase 1 foi aplicada parcialmente neste snapshot e está descrita no relatório local e não versionado `docs/fase-0/21-estabilizacao-pre-fase-1.md`. Algumas validações dessa última rodada permaneceram bloqueadas por indisponibilidade de dependências/ferramentas; resultados de checkpoints anteriores não devem ser tratados como validação do snapshot mais recente. O ZIP atual contém alterações de pré-Fase 1 ainda não commitadas na branch `chore/phase-0-restructure`, a partir do HEAD `51c76de`. A working tree não está limpa.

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
│   │   ├── uv.lock
│   │   ├── alembic.ini
│   │   └── vulpes_work/
│   │       ├── api/                 # app, dependencies, middleware e helpers HTTP
│   │       ├── core/                # config, DB, authz, errors, security e registry ORM
│   │       ├── domain/              # políticas puras, sem persistência ou HTTP
│   │       ├── modules/
│   │       │   ├── identity/       # router, schemas, service, repository e models
│   │       │   ├── workspace/      # router, schemas, service, repository e models
│   │       │   ├── work/           # router, schemas, service, repository e models
│   │       │   ├── reviews/        # router, schemas, service, repository e models
│   │       │   ├── integrations/   # router, schemas, service, repository, ports e adapters
│   │       │   ├── governance/     # router, service, repository, audit, retention e models
│   │       │   └── system/         # router, service, repository, worker_service e models
│   │       ├── services/           # adaptadores transversais: file_security, mail e oidc
│   │       └── worker.py           # runner do processo; delega para WorkerService
│   └── web/
│       ├── package.json
│       ├── package-lock.json
│       └── src/
│           ├── app/                # composição da aplicação
│           ├── features/           # auth, bootstrap e dashboard
│           └── shared/             # api, componentes e styles/tokens/reset/global
├── infrastructure/
│   ├── docker/                     # quatro Dockerfiles: Analytics, API, Web e backup
│   ├── database/init/
│   └── backup/
├── tests/
│   ├── conftest.py                 # escopo global leve
│   ├── analytics/                  # conftest e fakes do Analytics
│   └── api/                        # conftest e testes da API
├── spikes/rls/                     # experimento isolado, dependências fornecidas pela API
├── docs/
└── compose.yaml                    # oito serviços
```

Não foram criados microserviços, módulos vazios para capacidades futuras nem `packages/shared/`. Não foi criado `modules/files/`: as operações de arquivo desta baseline pertencem ao fluxo de evidências de `work`; `services/file_security` é o adaptador transversal de filesystem/ClamAV.

## Backend

- **Routers:** sete routers nos módulos funcionais recebem parâmetros/schemas, aplicam dependências HTTP, chamam Services e convertem respostas. A revisão estática não encontrou operações SQLAlchemy diretamente nos Controllers.
- **Services:** os sete módulos funcionais têm serviços por capacidade. Casos de uso, regras, autorização, coordenação de integrações e limites transacionais ficam na camada de aplicação.
- **Repositories:** encapsulam consultas e persistência por módulo. Não executam `commit()`/`rollback()`; as transações são coordenadas por Services/WorkerService.
- **Autorização:** `domain/permissions.py` contém políticas puras; `core/authorization_repository.py` carrega fatos e `core/authorization.py` aplica as políticas. Services não dependem de helpers HTTP.
- **Models ORM:** 36 classes distribuídas pelos sete módulos. `core/model_registry.py` importa todos os módulos necessários antes da inspeção de `Base.metadata` pelo Alembic.
- **Integrações:** `modules/integrations/ports.py` declara contratos; `adapters/fakes.py` contém fakes; `providers.py` centraliza a seleção dos adaptadores na composição da API e do worker. `IntegrationService` e `WorkerService` recebem contratos tipados por injeção e não instanciam fakes diretamente. `VULPES_FAKE_INTEGRATIONS` é opt-in (padrão `false`), e produção rejeita sua ativação. Nenhum adaptador Jira/GitHub real foi inventado.
- **Worker:** `worker.py` é o runner; `modules/system/worker_service.py` coordena scheduling, outbox, locking e estados de jobs. Fluxos de Jira, evidências e retenção delegam a Services das features. O worker não importa routers/controllers.
- **Adaptadores transversais preservados:** `services/file_security.py`, `services/mail.py` e `services/oidc.py`. Os antigos `services/audit.py`, `services/outbox.py` e `services/retention.py` foram removidos após migração dos consumidores para `governance` e `system`.

## Regras de governança aprovadas para a Fase 1

As regras abaixo são decisões de produto aprovadas e são normativas para a próxima implementação. Elas não significam que os modelos ORM atuais já estejam alinhados a todas elas; a adequação do domínio e das migrations será tratada na Fase 1.

- Cada projeto tem exatamente um Master ativo; não pode haver Masters simultâneos nem intervalo sem Master.
- Somente o Master administra membros, convites, composição de times e atribuições de papel. PO não administra membros.
- Transferência de Master deve ser atômica e auditada, mantendo exatamente um Master ativo.
- Master e PO não executam tarefas de desenvolvimento nem realizam revisão técnica. Podem administrar/ajustar o projeto e criar/manter documentação conforme permissões.
- Devs podem revisar tarefas de qualquer time quando formalmente designados, mas nunca o próprio trabalho.
- A aprovação final de uma entrega é exclusiva do Master.
- Convidados externos recebem permissões específicas e limitadas, cuja matriz detalhada ainda será especificada.

A quantidade máxima de pessoas com papel PO ainda não foi explicitamente definida. Não assumir uma cardinalidade antes de decisão do mantenedor.

## Compatibilidade e banco

- 78 operações HTTP foram preservadas na comparação antes/depois.
- 36 tabelas e 36 mappers ORM são carregados pelo registry.
- A comparação do metadata confirmou colunas, tipos, nulabilidade, defaults, FKs, constraints e índices equivalentes ao snapshot de entrada.
- Migrations existentes foram preservadas; apenas o import do registry na revision inicial foi ajustado. Nenhuma migration semântica de negócio foi criada.
- Alembic reconhece `0002_evidence_retention` como head e lista as duas revisions.
- A spike RLS permanece isolada; **6/6 testes** passaram em PostgreSQL descartável. Isso não integra RLS ao runtime nem aprova a futura estratégia multi-tenant.

## Frontend

- `apps/web/src/app/` contém composição/configuração de aplicação.
- `features/auth`, `features/bootstrap` e `features/dashboard` contêm páginas e componentes privados das features. `DashboardCharts` e `StatusPill` pertencem a `features/dashboard/components/` por serem usados exclusivamente pelo Dashboard.
- `shared/api`, `shared/components` e `shared/styles` contêm infraestrutura efetivamente compartilhada; `AuthLayout` permanece em `shared/components` por ser usado por mais de uma feature.
- `tokens.css`, `reset.css` e `global.css` fornecem tema escuro-base com `#09171F`, `#CEA17A` e `#3E4E5A`; o alternador claro/escuro foi removido. As páginas não foram redesenhadas integralmente.
- Na baseline anterior, `npm ci` e `npm run build` passaram. Na última rodada pré-Fase 1, a instalação npm ficou bloqueada por rede e o build não foi aprovado após as alterações de interface; consultar o relatório local 21. Não declarar o build da cópia mais recente aprovado até repetir a validação.

## Testes e isolamento

- `tests/conftest.py` é leve e não importa dependências exclusivas das aplicações.
- `tests/api/conftest.py` injeta somente a raiz da API.
- `tests/analytics/conftest.py` injeta somente a raiz do Analytics e contém suas fixtures/fakes.
- A baseline anterior à estabilização pré-Fase 1 teve Analytics **440/440** e API **32/32** aprovados no ambiente do mantenedor.
- No snapshot pré-Fase 1 descrito no relatório 21, a API teve **36 testes aprovados** usando o Python/pytest global; `uv sync --frozen` ficou bloqueado por rede, portanto essa execução não comprova a suíte no ambiente uv travado.
- A suíte Analytics integral não foi reexecutada na última rodada porque Streamlit não estava instalado no ambiente; a compilação Python passou.
- Ruff, mypy, pip-audit, build/testes Web, Docker e Gitleaks tiveram limitações de ambiente na última rodada. Consultar o relatório 21 para distinguir testes aprovados, bloqueados e ainda não executados.

## Dependências e infraestrutura

- Analytics e API permanecem projetos uv independentes com `pyproject.toml` e `uv.lock` próprios; as restrições de Pillow não foram unificadas.
- Web mantém `package.json` e `package-lock.json`; Docker/CI usam `npm ci`.
- Os quatro manifests `requirements*.txt` da raiz foram removidos após busca final sem consumidores em código, scripts, Docker, Compose ou CI. Suas dependências estão cobertas pelos manifests uv dos projetos correspondentes.
- `spikes/rls/requirements-spike.txt` foi removido: SQLAlchemy, psycopg e pytest são fornecidos pelo projeto API.
- Dependabot monitora os dois projetos uv e o projeto npm separadamente.
- Compose preserva oito serviços (`app`, `db`, `migrate`, `clamav`, `api`, `worker`, `backup`, `web`). Os seis alvos de imagem `app`, `api`, `migrate`, `worker`, `backup` e `web` foram construídos. `db` e `clamav` usam imagens upstream.
- Os quatro Dockerfiles mantêm as funções de Analytics, API/worker/migrations, Web e backup; volumes, ClamAV, PostgreSQL e backup foram preservados.

## Segurança e Git

- Gitleaks 8.30.1 local: varredura do histórico disponível com `--log-opts="--all" --redact` examinou 8 commits e aproximadamente 4,69 MB; resultado `no leaks found`.
- Os dois achados `generic-api-key` foram classificados como falso positivo de `.env.example` e fixture de teste, com fingerprints globais específicos por arquivo/regra/linha. A regra geral permanece ativa.
- Dez exceções históricas `sourcegraph-access-token` apontam para linhas de metadados `index <blob>..<blob> 100644` no patch binário/textual histórico `Vulpes_Hub-revisao.patch`; a inspeção confirmou hashes de objetos Git, não tokens. As exceções foram mantidas estreitas para não reescrever o histórico.
- O mantenedor confirmou o workflow remoto GitHub Actions aprovado, incluindo Analytics (Python 3.12/3.13), API/worker, Web e Gitleaks.
- Branch: `chore/phase-0-restructure`; checkpoint de código `1c0f943` e checkpoint local de fechamento posterior, um commit à frente de `origin`. Não foi feito push automático.
- A extração do ZIP inicialmente produziu 60 alertas de status por metadados de stat/finais de linha. A comparação byte a byte confirmou que o conteúdo de todos esses caminhos era idêntico aos blobs do HEAD; o índice foi atualizado sem alterar conteúdo, e a working tree agora está limpa. O CI verde informado pelo mantenedor corresponde ao checkpoint anterior; o commit local de fechamento precisa ser publicado para validar o HEAD final no GitHub Actions.

## Resultado e uso desta baseline

A organização arquitetural da Fase 0 está concluída. A última rodada pré-Fase 1 introduziu alterações pontuais na composição dos gateways, nos componentes React e nos tokens CSS, mas seu relatório registra validações que não puderam ser repetidas no ambiente disponível. O estado exato de cada validação está no registro local, não versionado, `docs/fase-0/21-estabilizacao-pre-fase-1.md`; não declarar a baseline integralmente validada até que os gates bloqueados sejam executados no ambiente do mantenedor e no CI do commit correspondente.

O Planejamento V1.1 (`docs/DOCUMENTO_GERAL.md`) é a fonte normativa do produto e contém as regras de governança aprovadas em 07/12/2026. O código atual ainda é uma baseline anterior à implementação da nova fundação multi-projeto; os modelos e migrations atuais não devem ser interpretados como implementação final dessas regras.
