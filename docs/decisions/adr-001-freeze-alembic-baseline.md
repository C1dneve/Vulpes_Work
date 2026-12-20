# ADR-001 — Congelar a baseline histórica do Alembic

- **Estado:** Freeze da baseline M1.0 validado em PostgreSQL real pelo mantenedor; revision M1.1 `0003_global_identity_models` e teste de upgrade populado implementados, aguardando execução específica pelo mantenedor. O CI completo é checkpoint final da Fase 1.
- **Data:** 17/12/2026
- **Escopo:** revisions `0001_phase1_initial` e `0002_evidence_retention`; não altera o modelo de domínio nem antecipa M2.

## 1. Contexto e problema

A revision `0001_phase1_initial` executava `Base.metadata.create_all()` e importava `core.model_registry`. Portanto, a criação de um banco novo dependia dos modelos que existissem no código no momento da instalação, e não do schema histórico da revision. Uma alteração futura em qualquer model poderia mudar silenciosamente o resultado de `0001`, apesar de o revision ID permanecer o mesmo.

A revision `0002_evidence_retention` usa operações explícitas e verificações de existência para acrescentar metadados de evidência e estruturas de retenção. A cadeia e os revision IDs precisam permanecer estáveis para instalações existentes.

## 2. Evidência histórica examinada

- `0001_phase1_initial` foi introduzida no commit `da326821f1bacd451c60d55ecb9e946925778e04` (05/12/2026), junto com o registry ORM e os sete arquivos de models.
- O histórico Git disponível não mostra alterações posteriores nesses sete arquivos de models ou no registry até o HEAD recebido (`37eeea79aa64c816a0d8ae676235206940e31f21`).
- A metadata dessa baseline contém **36 tabelas**, das quais **31** possuem `tenant_id`.
- A saída compilada da metadata para PostgreSQL e SQLite contém 77 instruções DDL por dialeto (criação de tabelas e índices), incluindo os índices parciais específicos de cada dialeto.

O ZIP contém a referência `origin/main` no mesmo SHA do HEAD. `git fetch origin` não pôde consultar o remoto vivo por falha de resolução DNS. Não há servidor PostgreSQL disponível no ambiente local. Para não deixar a validação apenas documental, foi preparado um teste PostgreSQL real e um serviço efêmero PostgreSQL 16 no job API do CI; a execução desse job ainda não está disponível neste checkpoint.

## 3. Decisão

Congelar a saída de DDL da metadata histórica em `vulpes_work.migrations.baseline_0001`:

- DDL PostgreSQL e SQLite são armazenados separadamente para preservar tipos e predicados de índices específicos de cada dialeto.
- A lista de tabelas, a lista tenant-scoped, as colunas e os índices da baseline ficam registrados como dados estáticos no snapshot.
- A revision `0001` executa somente esse snapshot. Ela não importa `Base`, o registry, nem models atuais.
- `0001` mantém o mesmo `revision`, `down_revision` e lugar na cadeia Alembic.
- `env.py` carrega `Base.metadata` e o registry atual somente quando a operação é explicitamente `--autogenerate`. A execução normal de migrations não importa o registry ORM atual.
- Mudanças futuras de schema devem ser implementadas em novas revisions explícitas. O snapshot `0001` não deve ser regenerado.

### Alternativas consideradas

1. **Manter `create_all()` dinâmico:** rejeitada, pois reproduz a dependência de modelos futuros que motivou este ADR.
2. **Copiar as classes ORM para dentro da migration:** rejeitada, pois duplica detalhes de implementação e ainda deixa a migration suscetível a imports/alterações do código da aplicação.
3. **Snapshot DDL versionado por dialeto:** escolhida, pois isola o histórico, preserva constraints e índices gerados pela metadata original e permite verificar a saída sem carregar o ORM futuro.

## 4. Validação executada

| Verificação | Resultado | Evidência |
|---|---|---|
| Snapshot contra a metadata original — PostgreSQL | Aprovado | `MetaData.create_all()` em mock PostgreSQL emitiu 77 instruções; conjunto normalizado idêntico ao snapshot PostgreSQL |
| Snapshot contra a metadata original — SQLite | Aprovado | `MetaData.create_all()` em mock SQLite emitiu 77 instruções; conjunto normalizado idêntico ao snapshot SQLite |
| Instalação SQLite do zero até `0001` | Aprovado | 36 tabelas, nomes de colunas e índices iguais ao snapshot |
| Upgrade SQLite `0001` → `0002` | Aprovado | Alembic chegou a `0002_evidence_retention`; 36 tabelas mantidas |
| Geração offline PostgreSQL de `0001` | Aprovado | Alembic gerou DDL com 36 `CREATE TABLE` e 71 instruções `CREATE POLICY`/RLS |
| Execução local em PostgreSQL real | **Não executada** | O ambiente desta execução não possui Docker, `psql` ou servidor PostgreSQL |
| Teste de integração PostgreSQL/RLS no CI | Configurado; execução pendente | `tests/api/test_postgres_migration_baseline.py` executa fresh install até `0002`, compara schema, confere RLS/policies/roles e testa isolamento de leitura/escrita; o job API provisiona PostgreSQL 16 |
| Upgrade de banco PostgreSQL existente em `0002` para `0003_global_identity_models` | **Implementado; validação PostgreSQL M1.1 pendente** | A revision `0003` e o teste de integração populado `0002 → 0003` foram adicionados em M1.1; o mantenedor deve executar essa bateria em PostgreSQL real. |

Testes automatizados adicionados em `tests/api/test_migration_baseline.py` validam a estabilidade dos fingerprints DDL, a ausência de imports ORM na revision histórica e a instalação/upgrade SQLite. `tests/api/test_postgres_migration_baseline.py` fornece a verificação de integração real, habilitada pelo serviço PostgreSQL do job API no CI; ela foi ignorada no ambiente local sem servidor.

Fingerprints SHA-256 das listas DDL congeladas:

- PostgreSQL: `d951c733d616b8b93af87e73800d117711d9f4024cbe851dde41270307ef7005`
- SQLite: `d582c2e1a5c3a00ab5b96dc9807907ceb5f3c969f9f689d1b4427366005e34db`

**Limite da evidência:** geração offline e equivalência de DDL PostgreSQL não provam a execução das policies, grants ou RLS em um servidor PostgreSQL real. Nenhuma afirmação de RLS validado é feita neste ADR.

## 5. Compatibilidade e consequências

- Bancos que já registram `0002_evidence_retention` não reexecutam `0001`; suas tabelas e dados não são alterados por este freeze.
- Instalações novas passam a reproduzir uma saída histórica determinística, independente dos models atuais.
- A revisão `0002` permanece com seu ID e implementação. Suas operações de upgrade continuam verificando a existência dos recursos tratados.
- Não houve backfill, renomeação ou remoção de Organization, memberships, papéis, convites, sessões ou dados legados.
- O downgrade de `0002` **não foi executado**: a revisão foi escrita com operações condicionais de upgrade, mas seu downgrade remove objetos/colunas sem registrar quais já existiam antes dela. Sem uma base real que confirme a proveniência desses objetos, executar esse rollback não é considerado seguro.
- O mantenedor já validou o freeze M1.0 em PostgreSQL real. A nova migration M1.1 está implementada; seu teste de upgrade populado a partir de `0002` deve ser executado pelo mantenedor em PostgreSQL real. SQLite apoia os testes de migration, mas não substitui a comprovação de RLS e grants PostgreSQL.

## 6. Arquivos afetados

- `apps/api/vulpes_work/migrations/baseline_0001.py` — snapshot imutável por dialeto.
- `apps/api/migrations/versions/0001_phase1_initial.py` — execução do snapshot e listas históricas estáticas.
- `apps/api/migrations/env.py` — import condicional do registry somente para autogenerate.
- `tests/api/test_migration_baseline.py` — fingerprints e instalação/upgrade SQLite.
- `tests/api/test_postgres_migration_baseline.py` — instalação PostgreSQL até `0002`, schema, roles, RLS e isolamento entre tenants.
- `.github/workflows/ci.yml` — serviço PostgreSQL 16 no job API.


## 7. Atualização de validação pelo mantenedor — 17/12/2026

O mantenedor executou localmente a instalação PostgreSQL 16 da baseline M1.0: as migrations `0001` e `0002`, 36 tabelas, colunas/índices, 71 policies, roles e os cenários de RLS passaram; a suíte da API ficou em `41 passed`. Essa execução valida a baseline PostgreSQL congelada descrita neste ADR. A migration M1.1 `0003_global_identity_models` e seu caminho de upgrade populado `0002 → 0003` foram implementados posteriormente e possuem teste dedicado, mas ainda precisam da execução PostgreSQL real pelo mantenedor. O CI completo permanece checkpoint de encerramento da Fase 1, conforme orientação do mantenedor.
