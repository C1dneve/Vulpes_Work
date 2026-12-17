# Arquitetura técnica atual — baseline pós-Fase 0 / pré-Fase 1

- **Snapshot inspecionado:** ZIP `Vulpes_Work.zip`, recebido em 08/12/2026.
- **Arquitetura estrutural aprovada:** Modular Monolith + MVC adaptado + Feature-First.
- **Natureza deste documento:** descrição *as-is* da estrutura técnica recebida, não arquitetura conceitual-alvo do produto.

> **Atenção:** este documento descreve a baseline técnica implementada antes da Fase 1, não a arquitetura-alvo. O domínio-alvo V1.2 está em [`modelo-dominio-alvo-v1.2.md`](modelo-dominio-alvo-v1.2.md), com permissões, fluxos e fronteiras em documentos separados.

## 1. Estado do snapshot e Git

- ZIP recebido: `Vulpes_Work.zip`.
- Raiz: os arquivos do repositório estão diretamente na raiz do ZIP (arquivos `README.md`, `compose.yaml`, `apps/`, `docs/` e `.git/`), sem diretório wrapper adicional.
- Branch: `chore/phase-0-restructure`.
- HEAD: `708d09e47b983f70176e1d86a935897f10f0c95a` (`docs(phase-0): fix the documents about the structure of the project and what they resolve or why this decision`).
- Upstream local: `origin/chore/phase-0-restructure`.
- Relação local HEAD/upstream: 0 commits à frente e 0 atrás.
- `git status --short --branch`: working tree limpa; sem staged, unstaged ou untracked não ignorados.
- Remoto configurado: `https://github.com/C1dneve/Vulpes_Work`. A consulta `git ls-remote` não pôde ser concluída por falha de resolução DNS no ambiente desta execução. Portanto, igualdade com `origin/*` é somente em relação à referência remota armazenada localmente no ZIP; não é confirmação independente do estado remoto atual.
- O mantenedor informou que as alterações estão enviadas ao GitHub e que a estabilização foi validada, incluindo GitHub Actions aprovado. Essa informação é registrada como confirmação do mantenedor, sem atribuir a aprovação a SHA ou execução remota não verificável aqui.

## 2. Árvore efetiva observada

```text
Vulpeswork/
├── apps/
│   ├── analytics-legacy/           # Streamlit independente
│   │   ├── application/ contracts/ domain/ services/ views/ tools/ assets/
│   │   ├── app.py, pyproject.toml, uv.lock
│   ├── api/                         # FastAPI + worker
│   │   ├── migrations/versions/     # Alembic
│   │   ├── pyproject.toml, uv.lock, alembic.ini
│   │   └── vulpes_work/
│   │       ├── api/                 # composição, dependencies, helpers
│   │       ├── core/                # config, DB, authz, errors, security, registry
│   │       ├── domain/              # policies e workflow puros
│   │       ├── modules/
│   │       │   ├── identity/
│   │       │   ├── workspace/
│   │       │   ├── work/
│   │       │   ├── reviews/
│   │       │   ├── integrations/    # ports, adapters/fakes, providers
│   │       │   ├── governance/
│   │       │   └── system/
│   │       ├── services/            # file_security, mail, oidc
│   │       └── worker.py
│   └── web/                         # React + TypeScript + Vite
│       └── src/
│           ├── app/
│           ├── features/auth/
│           ├── features/bootstrap/
│           ├── features/dashboard/
│           └── shared/api, shared/components, shared/styles
├── infrastructure/
│   ├── docker/                      # analytics, API, Web, backup
│   ├── database/init/
│   └── backup/
├── tests/
│   ├── analytics/
│   └── api/
├── spikes/rls/                      # experimento isolado
├── docs/
└── compose.yaml                    # oito serviços
```

## 3. Backend — estado atual

- **Estilo:** monólito modular Python/FastAPI. Os sete módulos funcionais são `identity`, `workspace`, `work`, `reviews`, `integrations`, `governance` e `system`.
- **Separação MVC adaptada:** routers recebem HTTP e delegam a Services; Repositories encapsulam persistência; regras puras vivem em `domain/` quando aplicável.
- **ORM:** inspeção estática encontrou 36 classes de modelo nos sete módulos. `core/model_registry.py` reúne os modelos para metadata/Alembic.
- **Rotas:** foram encontrados 74 decorators de rota nos routers dos módulos no snapshot recebido. Esse número descreve a API atual, não funcionalidades da V1.2.
- **Autorização atual:** `domain/permissions.py`, `core/authorization_repository.py` e `core/authorization.py` dividem políticas e fatos de persistência. O domínio atual usa papéis/escopos próprios do desenho de tenant existente.
- **Integrações:** `modules/integrations/ports.py` declara contratos; `modules/integrations/adapters/fakes.py` contém os fakes; `providers.py` seleciona gateways na composição. Sem adaptador real configurado, integração não deve simular sucesso. Não há prova no ZIP de gateway real funcional Jira/GitHub.
- **Worker:** `worker.py` é o runner; `modules/system/worker_service.py` coordena jobs/outbox. Serviços de aplicação recebem portas/gateways por composição.
- **Serviços transversais:** `services/file_security.py`, `services/mail.py` e `services/oidc.py`.

## 4. Divergências entre o domínio atual e o domínio-alvo V1.2

Estas divergências são intencionais de registrar. Não foram corrigidas no código porque a tarefa é documental/arquitetural e a implementação pertence à Fase 1.

| Tema | Baseline de código observada | Domínio-alvo V1.2 |
|---|---|---|
| Raiz de tenancy | `Organization` em `identity/models.py`; `TenantMixin.tenant_id` referencia `vw_organizations.id` | Projeto é a fronteira central; Organização empresarial não é obrigatória |
| Membership | `OrganizationMembership` e `CommunityMembership` | `ProjectMembership` conceitual por projeto |
| Papéis | `owner`, `admin`, `master`, `master_delegated`, `dev_team`; `RoleBinding` com scopes organization/community/team | Master, PO, Dev e Guest por projeto; um papel por pessoa/projeto |
| PO/Guest | Não existem papéis PO/Guest como papéis de projeto na constraint atual de RoleBinding | PO e Guest fazem parte do produto e precisam de matriz/permissões próprias |
| Comunidade/Projeto | `Community` referencia tenant; `Project` aponta para `community_id`; `community_id` não possui unicidade 1:1 demonstrada no model atual | Comunidade é criada automaticamente e tem exatamente 1:1 com Projeto |
| Titularidade | Não há `ownership_holder_id` no model `Project` atual | Titular atual é separado de `created_by` e Master |
| Criador | `Community.created_by` existe; `Project.created_by` não foi encontrado no model atual | `Project.created_by` é conceitualmente imutável |
| Flags de governança | Não foram encontrados `require_master`/`require_po` no `Project` atual | Flags independentes; regras de ausência e `governance_limited` |
| Jira | `Project.jira_project_key` é opcional e tem unicidade por tenant | Vínculo um-para-um entre Projeto Vulpeswork e projeto Jira, com exclusividade no Jira Project |
| GitHub | Integrações e sugestões com contratos/fakes | Vários repositórios por projeto, autorização explícita e escrita auditada |

**Consequência:** models, migrations, autorização e endpoints atuais não demonstram conformidade plena ao domínio V1.2. A Fase 1 deverá especificar migração da estrutura tenant atual para a fronteira de projeto, preservando dados e histórico sem descarte não autorizado. Não assumir que um renomeamento superficial de `Organization` para `Project` resolve as invariantes.

## 5. Frontend — estado atual

- React + TypeScript + Vite.
- Composição da aplicação em `src/app/`.
- Features existentes: `auth`, `bootstrap`, `dashboard`.
- Componentes compartilhados em `shared/components`; chamadas em `shared/api`; tokens/reset/global CSS em `shared/styles`.
- A implementação é uma fundação UI; não representa o mapa completo de telas V1.2 nem a UX final de seleção de projetos, ownership, Guest, Solo ou estados de governança.
- Tokens atuais trazem o tema escuro-base e a paleta aprovada; o redesign integral de telas continua planejado para fase própria.

## 6. Analytics legado

`apps/analytics-legacy/` permanece Streamlit e é uma aplicação independente com seu próprio `pyproject.toml` e `uv.lock`. A decisão aprovada é migrar funcionalidades e gráficos gradualmente para React, reaproveitando lógica útil enquanto a aplicação Streamlit permanece ativa. Não descartar ou substituir Analytics nesta preparação.

## 7. Banco e migrations atuais

- Banco principal definido no Compose: PostgreSQL 16.
- ORM SQLAlchemy, migrations Alembic em `apps/api/migrations/versions/`.
- Arquivos observados: `0001_phase1_initial.py` e `0002_evidence_scanning_retention.py` (revision ID interna `0002_evidence_retention`).
- A existência dessas migrations documenta o banco atual; não afirma que o esquema satisfaz o domínio-alvo V1.2.
- Nenhuma migration, tabela, coluna, índice ou dado foi alterado nesta execução.

## 8. Infraestrutura e CI observadas

- `compose.yaml` declara oito serviços: `app`, `db`, `migrate`, `clamav`, `api`, `worker`, `backup`, `web`.
- Quatro Dockerfiles em `infrastructure/docker/`: Analytics, API, Web e backup.
- Volumes de PostgreSQL, uploads, ClamAV e backups; rede privada do ClamAV conforme Compose.
- `.github/workflows/ci.yml` executa Analytics (Python 3.12/3.13), API/worker, build Web e Gitleaks. Dependabot está configurado.
- O mantenedor confirmou que a estabilização e GitHub Actions passaram após as alterações já enviadas. Não há neste ambiente logs/execução ou SHA remoto verificável; `git ls-remote` falhou por DNS.
- Não foram executados testes locais nesta tarefa, porque não houve mudança de código funcional.

## 9. Testes e isolamento

- `tests/api/` e `tests/analytics/` mantêm suites separadas.
- `tests/conftest.py` é compartilhado e `conftest.py` por aplicação delimita fixtures.
- A spike em `spikes/rls/` é isolada e possui Compose/testes próprios; não está integrada ao runtime.
- Não descrever RLS como proteção ativa da aplicação sem evidência de integração real e teste em runtime.

## 10. Documentação e versionamento

- `docs/fase-0/` e `docs/archive/` são preservados na cópia local e ignorados pelo Git.
- Documentos normativos V1.2 ficam em caminhos versionáveis: `docs/architecture/`, `docs/decisions/` e `docs/roadmap/`.
- A Pré-Fase 1 ajustou `.gitignore`/`.dockerignore` para manter configurações locais e histórico fora do GitHub/contexto de build sem excluir documentação normativa.
- `AGENTS.md` é local e ignorado somente por `.git/info/exclude`; `apps/analytics-legacy/config.json` é local/ignorado, com `config.example.json` como template público.
- `docs/DOCUMENTO_GERAL.md` V1.2 é a fonte normativa do produto; este arquivo permanece a descrição da baseline técnica legada. O estado corrente de branch, sincronização remota e evidências de execução não fazem parte desta referência histórica.

## 11. Limites da inspeção desta baseline

As tabelas e números acima descrevem o estado da implementação encontrado antes da Fase 1. Eles não afirmam que o domínio-alvo V1.2 já esteja implementado. A Pré-Fase 1 preparou documentação, configuração local, Git e Compose, sem alterar models, migrations, endpoints ou telas funcionais. O mantenedor autorizou a Fase 1 em 17/12/2026; este arquivo permanece como baseline histórica para comparar a implementação futura e não registra o estado corrente de branch, testes ou remoto.
