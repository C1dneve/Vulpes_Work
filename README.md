# Vulpeswork

Plataforma para centralizar a operação e a colaboração escrita de equipes de desenvolvimento, integrando Jira e GitHub sem substituí-los.

**Fonte normativa do produto:** [Documento Geral V1.2](docs/DOCUMENTO_GERAL.md).

**Arquitetura técnica atual:** [baseline pós-Fase 0](docs/architecture/to-be.md).

**Domínio-alvo:** [modelo conceitual V1.2](docs/architecture/modelo-dominio-alvo-v1.2.md).

A preparação Pré-Fase 1 consolida documentação e arquitetura conceitual. Não inicia a Fase 1 nem implementa as regras novas no runtime.

## Estado e arquitetura do repositório

A estrutura técnica aprovada é **Modular Monolith + MVC adaptado + Feature-First**. No snapshot de entrada desta rodada (ZIP `Vulpes_Work(3).zip`), a branch era `chore/phase-0-restructure`, HEAD `708d09e47b983f70176e1d86a935897f10f0c95a`, com upstream local `origin/chore/phase-0-restructure`. A working tree do ZIP já continha alterações documentais rastreadas e documentos V1.2 novos ainda não commitados, provenientes da primeira execução; portanto, não estava limpa. Nas referências empacotadas, a branch estava alinhada ao seu próprio upstream (0/0), mas divergia de `origin/main` (2 commits exclusivos da branch e 1 exclusivo de `origin/main`); a `main` local estava 3 commits atrás de `origin/main`. `git fetch origin` falhou nesta rodada por erro de resolução DNS. Esses dados descrevem somente as referências locais do ZIP e não garantem o estado atual do GitHub. O mantenedor informou que a estabilização e o GitHub Actions passaram.

| Caminho | Responsabilidade |
|---|---|
| `apps/api/` | FastAPI, domínio, módulos funcionais, Services, Repositories, worker e migrations Alembic. |
| `apps/web/` | Frontend React, TypeScript e Vite. |
| `apps/analytics-legacy/` | Development Analytics em Streamlit, mantido independente durante migração gradual para React. |
| `infrastructure/` | Dockerfiles, inicialização do banco e backup. |
| `tests/api/` e `tests/analytics/` | Suítes e fixtures isoladas por aplicação. |
| `spikes/rls/` | Prova de conceito isolada; não comprova RLS integrado ao runtime. |
| `compose.yaml` | Oito serviços Docker Compose. |
| `docs/` | Documentação normativa, arquitetura atual/alvo, desenvolvimento e operação. |

O código atual ainda contém uma baseline de tenancy baseada em `Organization`; ela não deve ser confundida com o domínio-alvo V1.2, no qual o projeto é a fronteira de isolamento e Organização empresarial não é obrigatória. Consulte a tabela de divergências em [`docs/architecture/to-be.md`](docs/architecture/to-be.md).

## Documentação ativa

| Documento | Finalidade |
|---|---|
| [`docs/DOCUMENTO_GERAL.md`](docs/DOCUMENTO_GERAL.md) | Fonte normativa do produto, V1.2. |
| [`docs/architecture/to-be.md`](docs/architecture/to-be.md) | Baseline técnica atual pós-Fase 0; apesar do nome histórico, descreve o estado *as-is*. |
| [`docs/architecture/modelo-dominio-alvo-v1.2.md`](docs/architecture/modelo-dominio-alvo-v1.2.md) | Entidades conceituais, cardinalidades e fronteiras de projeto. |
| [`docs/architecture/matriz-permissoes-v1.2.md`](docs/architecture/matriz-permissoes-v1.2.md) | Permissões por papel, recurso, titularidade e exceções. |
| [`docs/architecture/fluxos-governanca-v1.2.md`](docs/architecture/fluxos-governanca-v1.2.md) | Criação, transferências, Modo Solo, `governance_limited` e lifecycle. |
| [`docs/architecture/integracoes-e-fronteiras-v1.2.md`](docs/architecture/integracoes-e-fronteiras-v1.2.md) | Jira, GitHub, fontes de verdade, comunicação e arquivos. |
| [`docs/decisions/registro-decisoes-produto-v1.2.md`](docs/decisions/registro-decisoes-produto-v1.2.md) | Registro único de decisões aprovadas, propostas, pendências e substituições. |
| [`docs/roadmap/fases-e-marcos-v1.2.md`](docs/roadmap/fases-e-marcos-v1.2.md) | Roadmap e dependências das Fases 0 a 8. |
| [`docs/roadmap/backlog-fase-1-v1.2.md`](docs/roadmap/backlog-fase-1-v1.2.md) | Backlog detalhado da Fase 1 e gates. |
| [`docs/EXECUCAO_PRE_FASE_1_V1.2.md`](docs/EXECUCAO_PRE_FASE_1_V1.2.md) | Relatório desta consolidação, validações e gate. |
| [`docs/development/local-setup.md`](docs/development/local-setup.md) | Ambientes `uv`, npm, testes e validações locais. |
| [`docs/development/analytics-migration-reference.md`](docs/development/analytics-migration-reference.md) | Referência para migração gradual do Analytics. |
| [`docs/operations/docker-compose.md`](docs/operations/docker-compose.md) | Serviços, containers, banco, migrations, ClamAV e backup. |
| [`docs/references/identidade-visual/`](docs/references/identidade-visual/) | Referências visuais aprovadas. |

Relatórios internos e registros históricos de `docs/fase-0/` e `docs/archive/` continuam ignorados pelo Git por política anterior. Eles foram preservados no ZIP como material local/histórico. A documentação normativa V1.2 está nos diretórios versionáveis listados acima.

## Regras centrais do domínio V1.2

- Conta global pode participar de vários projetos privados; papéis e memberships são definidos por projeto.
- Projeto é a fronteira de isolamento; não se exige Organização empresarial.
- Comunidade é criada automaticamente e tem relação exatamente 1:1 com projeto.
- Criador original, titular atual e Master são conceitos diferentes.
- `require_master` e `require_po` são independentes. Há no máximo um Master; ausência pode ser válida quando `require_master=false`. Com `require_po=true`, existe exatamente um PO ativo: se houver Master ativo, o PO deve ser outra pessoa; se não houver Master ativo, o criador pode ser o único PO e membro do projeto. Se o criador assumir Master e ainda faltar PO distinto, o projeto permanece em rascunho até aceite do convite e atribuição efetiva de PO, ou até desativação de `require_po` antes da ativação.
- Somente Master administra memberships, convites, papéis e composição dos times.
- Master aprova definitivamente; Dev executa e pode revisar trabalho de outro Dev, nunca o próprio; PO não executa/revisa no modo normal.
- Guest recebe permissões específicas selecionáveis. Modo Solo é política operacional auditada, não um papel.
- Um projeto Vulpeswork associa-se a um projeto Jira; pode conectar vários repositórios GitHub.

Detalhes e decisões pendentes estão na [V1.2](docs/DOCUMENTO_GERAL.md) e no [registro de decisões](docs/decisions/registro-decisoes-produto-v1.2.md).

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

Execute a partir da raiz. `.env.example` contém placeholders e serve para validar interpolação/configuração e construir imagens; não use esses valores para iniciar serviços:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Para executar a aplicação, crie `.env` local a partir do exemplo e substitua os valores obrigatórios por segredos fortes e exclusivos. Nunca versione `.env` real.

### Gitleaks

Para reproduzir a varredura do histórico Git disponível localmente:

```powershell
gitleaks detect --source . --log-opts="--all" --redact --no-color --exit-code 1
```

A confirmação de GitHub Actions aprovado foi fornecida pelo mantenedor; a execução remota não pôde ser consultada neste ambiente.

## Dependências

Analytics e API são projetos `uv` independentes, cada qual com `pyproject.toml` e `uv.lock`. O frontend mantém `package.json` e `package-lock.json`, utilizando `npm ci`. Não reintroduzir os antigos `requirements*.txt` da raiz sem consumidores e justificativa técnica.

## Identidade visual

Tema escuro como padrão; raposa natural/orgânica como elemento central; lua complementar; efeitos discretos e elegantes. Paleta-base aprovada: `#09171F`, `#CEA17A` e `#3E4E5A`.

## Status da preparação

A documentação normativa V1.2 e o backlog da Fase 1 foram consolidados e receberam uma rodada corretiva pós-revisão. A Fase 1 **não foi iniciada**. Antes da implementação, o mantenedor deve revisar/aprovar o pacote e fechar as decisões ainda abertas: transferência de titularidade (D-01/D-02), ausência/inatividade de PO depois da ativação (D-03), permissões mínimas do Modo Solo (D-05), Guest (D-06), retenção/lifecycle (D-07), recuperação de Master (D-08), cardinalidade de PO opcional (D-15), política geral de convites/autenticação (D-16) e momento de obrigatoriedade do vínculo Jira (D-17). A criação inicial com PO obrigatório e criador sozinho (D-04) foi resolvida nesta rodada.
