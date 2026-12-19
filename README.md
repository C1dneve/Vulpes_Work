# Vulpeswork

Plataforma para centralizar a operação e colaboração de equipes de desenvolvimento, integrando Jira e GitHub sem substituí-los.

**Fonte normativa do produto:** [Documento Geral V1.2](docs/DOCUMENTO_GERAL.md).
**Baseline técnica implementada:** [fotografia anterior à Fase 1](docs/architecture/baseline-implementada-pre-fase-1.md).
**Domínio-alvo:** [modelo conceitual V1.2](docs/architecture/modelo-dominio-alvo-v1.2.md).

A Fase 0 e a Pré-Fase 1 estão concluídas. **O mantenedor autorizou a Fase 1 em 17/12/2026.** M1.0 e M1.1 foram validados pelo mantenedor; M1.2–M1.5 estão implementados nesta cópia. A validação integrada geral, incluindo frontend, Mailpit, navegador, PostgreSQL e CI, será o checkpoint M1.6.

## Arquitetura aprovada

- Modular Monolith.
- MVC adaptado e arquitetura orientada a features.
- Backend FastAPI/Python.
- Frontend React + TypeScript + Vite.
- PostgreSQL, SQLAlchemy e Alembic.
- Python gerenciado por `uv`; frontend por `npm`.
- Development Analytics em Streamlit preservado temporariamente, com migração gradual de funcionalidades para React.

## Estrutura do repositório

| Caminho | Responsabilidade |
|---|---|
| `apps/api/` | FastAPI, domínio, módulos funcionais, services, repositories, worker e migrations Alembic. |
| `apps/web/` | Frontend React, TypeScript e Vite. |
| `apps/analytics-legacy/` | Development Analytics Streamlit, aplicação independente. |
| `infrastructure/` | Dockerfiles, inicialização do banco e backup. |
| `tests/api/` e `tests/analytics/` | Suítes e fixtures separadas por aplicação. |
| `spikes/rls/` | Spike isolada; não comprova RLS integrada ao runtime. |
| `compose.yaml` | Oito serviços padrão no Docker Compose, mais Mailpit opcional no profile `dev-mail`. |
| `docs/` | Documentação normativa, arquitetura, decisões, roadmap, desenvolvimento e operação. |

O código legado ainda utiliza `Organization` como raiz de tenancy e autorização. O domínio-alvo aprovado usa `Project` como fronteira principal. Essa migração está especificada, mas **não foi implementada nesta Pré-Fase 1**.

## Documentação principal

- [Documento Geral V1.2](docs/DOCUMENTO_GERAL.md) — fonte normativa do produto.
- [Registro de decisões V1.2](docs/decisions/registro-decisoes-produto-v1.2.md) — decisões aprovadas, propostas e pendências.
- [Baseline implementada pré-Fase 1](docs/architecture/baseline-implementada-pre-fase-1.md) — fotografia da arquitetura implementada antes da Fase 1.
- [Modelo de domínio-alvo](docs/architecture/modelo-dominio-alvo-v1.2.md).
- [Matriz de permissões](docs/architecture/matriz-permissoes-v1.2.md).
- [Fluxos de governança](docs/architecture/fluxos-governanca-v1.2.md).
- [Integrações e fronteiras](docs/architecture/integracoes-e-fronteiras-v1.2.md).
- [Especificação técnica da Fase 1](docs/architecture/especificacao-tecnica-fase-1-v1.2.md).
- [Threat model da Fase 1](docs/architecture/threat-model-fase-1-v1.2.md).
- [Entregas M1.1–M1.5](docs/README.md#entregas-de-m1).
- [Backlog Fase 1](docs/roadmap/backlog-fase-1-v1.2.md).
- [Especificação dos oito milestones](docs/roadmap/milestones-fase-1-v1.2.md).
- [Setup local](docs/development/local-setup.md) e [Docker Compose](docs/operations/docker-compose.md).

Os diretórios `docs/fase-0/` e `docs/archive/` são documentos históricos preservados apenas localmente e ignorados pelo Git. A documentação normativa ativa permanece em `docs/` fora desses diretórios.

## Decisões centrais consolidadas

- Project é fronteira de isolamento; Community é 1:1; Team pertence diretamente a Project.
- Titularidade exige destinatário já membro ativo e aceite formal.
- Ausência de PO obrigatório após ativação possui estado próprio; trabalho já autorizado continua e operações dependentes do PO são bloqueadas.
- Modo Solo não concede permissões adicionais; a pessoa mantém o papel formal.
- Guest tem grants individuais, deny-by-default; administração, times/memberships e auditoria completa são negados.
- A Fase 1 contempla arquivamento, exclusão lógica e restauração, sem purga automática.
- Recuperação excepcional de Master exige verificação reforçada e auditoria; seus parâmetros de inatividade/espera ainda precisam de aprovação.
- PO é 0..1 quando opcional e exatamente 1 quando obrigatório em governança válida.
- Convites duram sete dias, tokens são de uso único, revogáveis, reenvio gera novo token e rate limiting é obrigatório.
- Projeto pode ser criado/ativado sem Jira; ticket management exige associação Jira válida.

## Desenvolvimento local

### Analytics (Streamlit)

```powershell
Copy-Item apps/analytics-legacy/config.example.json apps/analytics-legacy/config.json
cd apps/analytics-legacy
uv lock --check
uv sync --frozen --all-groups
uv run --frozen streamlit run app.py
uv run --frozen pytest ../../tests/analytics -q
```

A cópia de `config.example.json` para `config.json` é necessária para executar o serviço Analytics via Compose. `config.json` é local e ignorado; somente o exemplo é versionado.

### API e worker

```powershell
cd apps/api
uv lock --check
uv sync --frozen --all-groups
uv run --frozen pytest ../../tests/api -q
uv run --frozen alembic -c alembic.ini heads
```

### Frontend Web

```powershell
cd apps/web
npm ci
npm run build
```

### Docker Compose

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Para iniciar serviços, crie `.env` local com valores reais e fortes; não use placeholders operacionais. Consulte [o guia de setup](docs/development/local-setup.md) para comandos de desenvolvimento local, validações e a spike isolada de RLS (opcional, sujeita a ADR).

## Política de arquivos locais

- `AGENTS.md`: instruções locais para IAs, excluído somente pelo `.git/info/exclude`; não deve ser publicado.
- `apps/analytics-legacy/config.json`: configuração real local, ignorada por `.gitignore`.
- `apps/analytics-legacy/config.example.json`: template versionado, sem dados privados.
- `docs/fase-0/` e `docs/archive/`: histórico local preservado e ignorado.
- `.env`, caches, ambientes virtuais, logs e artefatos temporários: não versionar.

## Estado atual e próximo milestone

- **Fase 0:** concluída.
- **Pré-Fase 1:** concluída e aprovada pelo mantenedor.
- **Fase 1:** autorizada em 17/12/2026.
- **Estado atual:** M1.0/M1.1 validados pelo mantenedor; M1.2–M1.5 implementados na cópia de trabalho; validação integrada reservada para M1.6.
- **Próximo passo:** M1.6 — estabilização e aceite da Fase 1. O CI completo é executado nesse checkpoint final, não entre milestones.

A execução deve avançar um milestone por vez. A aceitação de M1 não aprova automaticamente M2–M8; cada milestone posterior depende da aceitação dos anteriores e dos seus próprios gates. Somente a Fase 1 está autorizada neste momento; as Fases 2–8 permanecem no roadmap, sem autorização de execução. Consulte a [especificação técnica](docs/architecture/especificacao-tecnica-fase-1-v1.2.md), o [backlog](docs/roadmap/backlog-fase-1-v1.2.md) e o [plano de milestones](docs/roadmap/milestones-fase-1-v1.2.md) para os gates aplicáveis.
