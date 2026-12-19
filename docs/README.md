# Índice da documentação

## Produto e decisões normativas

- [Documento Geral V1.2](DOCUMENTO_GERAL.md) — fonte normativa do produto.
- [Registro de decisões V1.2](decisions/registro-decisoes-produto-v1.2.md) — aprovadas, propostas, pendentes e substituídas.
- [ADR-001 — Freeze Alembic](decisions/adr-001-freeze-alembic-baseline.md) — snapshot histórico 0001, evidências e limites da validação PostgreSQL.
- [ADR-002 — Sessão, cookie e CSRF](decisions/adr-002-sessao-cookie-csrf.md) — sessão server-side, expiração, cookies e proteção CSRF.
- [ADR-003 — Google OIDC e linking](decisions/adr-003-google-oidc-linking.md) — fluxo OIDC e associação explícita de identidades.
- [ADR-004 — Rate limiting de identidade](decisions/adr-004-rate-limiting-identidade.md) — limites persistentes e atômicos no PostgreSQL.

## Arquitetura

- [Baseline implementada pré-Fase 1](architecture/baseline-implementada-pre-fase-1.md) — estado efetivo do código antes da implementação da Fase 1.
- [Modelo de domínio-alvo V1.2](architecture/modelo-dominio-alvo-v1.2.md) — entidades e cardinalidades conceituais.
- [Matriz de permissões V1.2](architecture/matriz-permissoes-v1.2.md) — papel/recurso/ação.
- [Fluxos de governança V1.2](architecture/fluxos-governanca-v1.2.md) — criação, transferências, ausência de Master, Solo e lifecycle.
- [Integrações e fronteiras V1.2](architecture/integracoes-e-fronteiras-v1.2.md) — Jira, GitHub, fontes de verdade e limites.
- [Especificação técnica da Fase 1](architecture/especificacao-tecnica-fase-1-v1.2.md) — arquitetura-alvo, domínio, identidade, autorização, isolamento, migração e aceite.
- [Threat model da Fase 1](architecture/threat-model-fase-1-v1.2.md) — ameaças, severidade, mitigação e testes.

## Roadmap

- [Fases e marcos V1.2](roadmap/fases-e-marcos-v1.2.md) — mapa das Fases 0 a 8 e dependências.
- [Backlog Fase 1 V1.2](roadmap/backlog-fase-1-v1.2.md) — itens, dependências, critérios de aceite e gates.
- [Especificação dos oito milestones](roadmap/milestones-fase-1-v1.2.md) — escopo, endpoints, interfaces, testes, aceite, bloqueios e evidências por milestone.

## Desenvolvimento e operação

- [Setup local](development/local-setup.md)
- [Referência de migração do Analytics](development/analytics-migration-reference.md)
- [Docker Compose e operação](operations/docker-compose.md)

## Identidade visual

- [Referências de identidade visual](references/identidade-visual/README.md)

## Estado e histórico local

A Fase 0 e a Pré-Fase 1 estão concluídas; a Fase 1 foi autorizada em 17/12/2026 e M1 — Identidade e autenticação — está em execução, com M1.0 parcialmente validado e execução PostgreSQL real pendente. Relatórios temporários e inventários de execução permanecem em `archive/` apenas na cópia local e são ignorados pelo Git. Eles não substituem a documentação normativa ativa.
