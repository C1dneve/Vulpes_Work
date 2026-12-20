# Plano de execução por milestones — Fase 1 Vulpeswork V1.2

- **Versão:** 1.2
- **Estado:** Fase 1 autorizada em 17/12/2026; M1 em execução. M1.0 e M1.1 validados pelo mantenedor; M1.2–M1.5 implementados na cópia de trabalho. Validação integrada conjunta reservada para M1.6. O CI completo é checkpoint de encerramento da Fase 1, conforme orientação do mantenedor, e não gate de cada milestone.
- **Especificação de arquitetura:** [`../architecture/especificacao-tecnica-fase-1-v1.2.md`](../architecture/especificacao-tecnica-fase-1-v1.2.md)
- **Threat model:** [`../architecture/threat-model-fase-1-v1.2.md`](../architecture/threat-model-fase-1-v1.2.md)

## Regras de execução

- Implementar um milestone por vez, com branch/PR e evidência própria.
- Não avançar quando um milestone anterior tiver invariantes ou testes de segurança pendentes.
- Manter a Fase 1 limitada à fundação multi-projeto. Tickets completos, workflow Jira, comunicação completa, integrações GitHub de escrita, alertas avançados e dashboards permanecem em fases futuras.
- Toda operação protegida é autorizada no backend. Frontend não é barreira.
- Toda migration deve funcionar em PostgreSQL; SQLite pode apoiar unit tests, mas não comprova o isolamento escolhido nem concorrência PostgreSQL. Testes específicos de RLS são exigidos somente se a ADR adotar RLS.
- As decisões de produto aprovadas não são reabertas por conveniência; parâmetros técnicos ainda não definidos são gates.
- Os endpoints são contratos esperados/ilustrativos até a aprovação dos detalhes técnicos do milestone correspondente.
- A aceitação de um milestone não aprova automaticamente o seguinte; somente a Fase 1 está autorizada neste momento.
- Gates de M2–M8 não bloqueiam M1; a distribuição normativa está na seção 18 da especificação técnica.

---

## M1 — Identidade e autenticação

**Objetivo:** entregar conta global segura, com autenticação local e Google, verificação de e-mail, recuperação e sessão revogável.

**Dependências/gates antes da implementação funcional:** ADR de sessão; estratégia de e-mail de desenvolvimento/teste; URLs de callback de teste; congelamento e validação PostgreSQL da baseline Alembic (`0001`/`0002`) antes de alterar models ou migrations funcionais. AUTH-01 e AUTH-02 foram aprovadas pelo mantenedor em 17/12/2026 e devem ser implementadas conforme os parâmetros aprovados. D-10 de SMTP/quotas de produção não é gate para desenvolvimento/teste local, mas permanece gate operacional antes da produção.

**Escopo funcional:** cadastro por e-mail e senha; login/logout; verificação de e-mail; login Google; associação explícita de identidades; recuperação de conta; consulta/revogação de sessão; desativação de conta.

**Escopo técnico:** `UserAccount`, `ExternalIdentity`, `UserSession`, tokens de verificação/reset; hashing de senha; OIDC Authorization Code + PKCE/state/nonce; cookie seguro/CSRF ou contrato alternativo aprovado; rate limiting; anti-enumeração; logs redigidos.

**Entidades:** UserAccount, ExternalIdentity, UserSession, EmailVerification, PasswordReset, PlatformSecurityEvent.

**Endpoints esperados:** `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `POST /auth/logout-all`, `GET /auth/session`, `POST /auth/email/verify`, `POST /auth/email/resend`, `POST /auth/password/forgot`, `POST /auth/password/reset`, `GET /auth/google/start`, `GET /auth/google/callback`.

**Interfaces esperadas:** cadastro/login; verificação de e-mail; recuperação; feedback neutro para e-mail inexistente; associação de conta; estado de sessão.

**Testes obrigatórios:** hash de senha; login correto/incorreto; enumeração; rate limits; reset/verify expirado/replay; revogação; cookie flags e CSRF; OIDC com state/nonce/issuer/audience incorretos; associação sem e-mail verificado; sessão após desativação.

**Critérios de aceite:** conta é global; e-mail normalizado único; sessão não persiste token em claro; tokens são single-use e hash-only; usuário não consegue associar identidade de terceiro; logout/reset revoga sessão; CI executa testes sem segredos reais.

**Bloqueios de M1:** ausência de estratégia funcional de e-mail para desenvolvimento/teste ou callback de teste; parâmetros de sessão/reset/rate limit/bloqueio ainda indefinidos; baseline Alembic não congelada; contrato OIDC/linking sem aprovação. Provedor SMTP e quotas de produção (D-10) são gate operacional antes da produção, não pré-requisito geral de M1.

**Evidências:** migrations fresh/upgrade; testes de API; logs sem segredo; fluxo OIDC em ambiente de teste; CI verde.

### Registro de execução — 17/12/2026

**M1.0 — baseline e contratos: validado localmente pelo mantenedor.**

- Branch local: `feat/m1-identity-auth`, baseada no HEAD recebido `37eeea7`. O `git fetch origin` não pôde consultar o remoto ao vivo por falha de DNS; a referência `origin/main` incluída no pacote apontava para o mesmo SHA.
- `0001_phase1_initial` foi isolada do registry ORM por snapshot DDL por dialeto; IDs e cadeia Alembic preservados. Snapshot: 36 tabelas, 31 tenant-scoped.
- ADR-002 (sessão/cookie/CSRF), ADR-003 (Google OIDC/linking) e ADR-004 (rate limiting PostgreSQL atômico) registram as decisões técnicas para M1 sem alterar o escopo de produto aprovado.
- Equivalência do DDL com a metadata original verificada em PostgreSQL e SQLite por compilação; instalação SQLite do zero em `0001` e upgrade até `0002` passaram, com tabelas, colunas e índices conferidos.
- DDL PostgreSQL offline gerado. A execução local PostgreSQL/RLS não foi possível: não há Docker, `psql` ou servidor PostgreSQL neste ambiente. Foi adicionado `tests/api/test_postgres_migration_baseline.py` e o job API do CI agora provisiona PostgreSQL 16 para validar migrations, schema, roles, RLS e isolamento real; a execução do job ainda está pendente.
- Não foram alterados models de identidade, dados, autenticação, frontend ou funcionalidades Organization. Nenhuma revision funcional M1 foi criada.

**Validação de M1.0 pelo mantenedor em 17/12/2026:** 41 testes da API passaram com PostgreSQL real configurado; os cenários de baseline/RLS passaram; build do frontend passou; 440 testes do Analytics passaram; Ruff, mypy, pip-audit e Gitleaks passaram. O CI completo foi definido pelo mantenedor como checkpoint de encerramento da Fase 1, não como bloqueio entre milestones. O teste PostgreSQL dedicado de M1.1 cobre também o upgrade populado `0002 → 0003`.

---


### Registro de execução — M1.1 — 18/12/2026

**Estado: validado pelo mantenedor.** A suíte PostgreSQL real passou com `52 passed`, sem skips ou falhas, incluindo a instalação histórica, upgrade populado `0002 → 0003`, RLS e rollback específico `0003 → 0002`.

- Criada a revision `0003_global_identity_models`, imediatamente após `0002_evidence_retention`.
- `vw_users` continua sendo a única tabela de usuários; IDs, FKs e campos `oidc_issuer`/`oidc_subject` legados foram preservados.
- `email_normalized` é gerado no banco por `lower(trim(email))` e possui índice único. A migration falha antes de alterar o schema em caso de e-mail vazio, colisão de normalização, par OIDC parcial ou issuer legado não Google.
- Adicionados `password_hash` nullable, `email_verified_at`, `ExternalIdentity`, `EmailVerification`, `PasswordReset`, `absolute_expires_at` e `last_activity_at`.
- OIDC Google legado é copiado para `vw_external_identities`; `email_verified_at` só é preenchido quando a associação Google legada comprova o fluxo anterior com `email_verified=true`. As colunas legadas continuam presentes.
- Sessões antigas recebem `absolute_expires_at = expires_at` e `last_activity_at = created_at`, sem estender sua validade.
- No PostgreSQL, as novas tabelas recebem RLS `ENABLE/FORCE` e acesso somente para `vulpes_runtime`; o worker não recebe grants nem policies.
- Downgrade `0003 → 0002` é condicionado: bloqueia quando há tokens, senha local, verificação nova ou identidade não representável nas colunas legadas.
- O mantenedor executou a bateria no PostgreSQL real: `52 passed`, sem skips. A instalação limpa, o upgrade populado, roles, grants, RLS e rollback específico passaram.
- A inconsistência histórica do downgrade completo `0002 → 0001 → base` permanece documentada como dívida preexistente; o teste de M1.1 valida rollback apenas até `0002` e limpa o banco descartável sem percorrer a cadeia histórica problemática.

### Registro de execução — M1.2 — 18/12/2026

**Estado: implementação da API concluída na cópia de trabalho; validação PostgreSQL concorrente pendente.**

- Criada `0004_identity_rate_limits`, subsequente a `0003_global_identity_models`, com `vw_identity_rate_limits`, índices/constraints, RLS ENABLE/FORCE e grants/policy apenas para `vulpes_runtime`.
- Implementado `POST /auth/register`, `POST /auth/login`, `POST /auth/email/verify`, `POST /auth/email/resend`, `POST /auth/password/forgot` e `POST /auth/password/reset`.
- Senhas usam Argon2id PHC da dependência `cryptography` já existente, sem implementação criptográfica própria; mínimo 12, máximo 128, sem truncamento.
- Tokens de verificação (24h) e reset (30min) são aleatórios, single-use e armazenados apenas por hash; reenvio revoga tokens anteriores.
- Login é genérico para conta inexistente, senha incorreta, conta desativada ou não verificada; cadastro e recuperação usam resposta neutra. Reset revoga todas as sessões.
- Rate limit persistente/HMAC implementa limites aprovados, upsert atômico, commit independente das operações de negócio, Retry-After e fail-closed quando o armazenamento falha.
- Configuração documentada: `IDENTITY_RATE_LIMIT_SECRET` exclusivo e obrigatório em produção; `PUBLIC_WEB_URL` exige HTTPS em produção. SMTP permanece pluggable; sem configuração, `DisabledMailer` preserva dados e informa que entrega não está configurada.
- ADR-006 registra os parâmetros Argon2id; ADR-004 foi atualizado para implementação.
- Testes locais nesta cópia: `73 passed, 1 skipped`; o único skip é PostgreSQL real, indisponível nesta sessão. O teste PostgreSQL foi ampliado para 12 upserts concorrentes via sessões independentes usando `vulpes_runtime`, verificando sequencialidade e persistência. Essa integração precisa ser executada pelo mantenedor.
- O login M1.2 emite `vw_session` como cookie HttpOnly e não serializa o token. A resolução desse cookie no `ContextDep`, renovação/revogação integrada e CSRF ficam em M1.3; as rotas legadas ainda mantêm o contrato Bearer até essa migração. Telas e Mailpit são M1.5. O CI completo permanece checkpoint final M1.6/Fase 1.


### Registro de execução — M1.3 e M1.4 — 18/12/2026

**M1.3 — Sessões e CSRF:** implementada a resolução central por cookie `vw_session`, token opaco hash-only, renovação controlada somente depois de CSRF válido, expiração idle de 12 horas e absoluta de 7 dias, revogação individual/global, consulta de sessão, token CSRF sincronizador, validação obrigatória de `Origin`/`Referer` e `X-CSRF-Token` para operações mutáveis autenticadas por cookie. A migration `0005_sessions_csrf_audit` adiciona hash CSRF e auditoria global (criação/revogação de sessão e eventos de identidade); o worker perde privilégios na tabela de sessões e auditoria. Bearer permanece apenas como adapter de teste/compatibilidade explícita, desabilitado por padrão e proibido em produção.

**M1.4 — Google OIDC:** implementado Authorization Code com Authlib e PKCE S256; `state`, nonce e verifier no contexto OIDC temporário separado do cookie persistente; callback com redirect limpo sem código de autorização em URL pós-retorno; criação de conta Google nova sem Organization; recusa de auto-vinculação por igualdade de e-mail; associação explícita com sessão original ativa, reautenticação local por senha (janela de 10 minutos), limite de 5 falhas por usuário/IP em 15 minutos, auditoria e prevenção de replay. Claims/assinatura/issuer/audience/expiração são validados por Authlib; a camada de aplicação exige Google issuer, subject estável e e-mail verificado.

**Hardening operacional:** API Compose passa `IDENTITY_RATE_LIMIT_SECRET` e `PUBLIC_WEB_URL`, enquanto worker não recebe o segredo HMAC. `VULPES_PROCESS_ROLE` distingue API/worker/migrate. A rede `api_edge` contém somente Nginx e API; Uvicorn confia headers encaminhados só do IP fixo do Nginx. Access logs Uvicorn são desligados e o Nginx não registra query string, evitando vazamento de `code`/`state` OIDC. ADR-007 documenta os limites de confiança.

**Verificações locais nesta cópia:** suíte da API via Python disponível no ambiente `89 passed, 1 skipped`; o único skip é `test_postgres_migration_baseline.py`, pois esta sessão não tem Docker/PostgreSQL. Também passaram `uv lock --check`, `compileall` e parse YAML do Compose. Ruff/mypy e `docker compose config/build` não estavam disponíveis nesta sessão. Testes OIDC usam provedor fake; nenhuma credencial Google real foi utilizada.

**Pendências da validação integrada pelo mantenedor:** executar PostgreSQL real para roles/RLS, sessão, auditoria e rate limit concorrente; validar a configuração Compose e, quando credenciais de homologação estiverem disponíveis, confirmar callback Google real. O mantenedor decidiu concentrar a validação integrada M1.2–M1.5 em M1.6, após concluir a implementação frontend/Mailpit. O CI completo permanece checkpoint final da Fase 1.

### Registro de execução — M1.5 — 18/12/2026

**Estado: implementação entregue na cópia de trabalho; build/navegador/Mailpit e bateria integrada reservados para M1.6.**

- Frontend React atualizado para cadastro, login local, verificação/reenvio, recuperação/reset, login Google e gerenciamento/associação Google.
- Cliente HTTP usa `credentials: include`, cookie HttpOnly e CSRF em mutations autenticadas. Não há access token no JavaScript nem em sessionStorage/localStorage; o cache legado conhecido é removido e hashes antigos `#access_token`/query `access_token` são limpos.
- Tokens de verificação/reset são lidos uma vez e removidos da URL antes da montagem de React. Nginx serve o shell sem cache, envia `Referrer-Policy: no-referrer` e não registra query string.
- O cliente atualiza CSRF uma vez quando a API retorna um erro `csrf_*`; não repete 403 de permissão. Sessão efetivamente expirada redireciona para login; 401 de senha de reautenticação incorreta não encerra sessão válida.
- Bootstrap inicial coleta senha, usa o serviço central de identidade/Argon2id, cria Owner não verificado, mantém Organization + membership + Owner + bootstrap + auditoria na mesma transação e só permite login após verificação. Falha de SMTP não duplica o bootstrap; reenvio permanece disponível.
- Mailer oferece mensagem multipart texto/HTML. Mailpit opcional em profile `dev-mail`, imagem fixa `axllent/mailpit:v1.35.1`, SMTP 1025 e UI 8025 publicados apenas em loopback, sem relay externo. SMTP sem TLS é rejeitado em produção quando habilitado.
- Documentação da entrega em `docs/delivery/M1.5-frontend-bootstrap-mailpit.md`; ADR-008 registra as decisões de bootstrap/e-mail/Mailpit.
- Validação técnica nesta cópia: `PYTHONPATH=apps/api python -m pytest tests/api -q -rs` — **96 passed, 1 skipped, 55 warnings**; execução feita com o Python/bibliotecas disponíveis no ambiente, não com o ambiente `uv` travado. O único skip é a integração PostgreSQL por ausência de `M1_POSTGRES_TEST_URL`. Também passaram `uv lock --check`, `compileall`, parse de 16 fontes TS/TSX sem diagnóstico de sintaxe, verificação de imports relativos e parse YAML/assertions do `compose.yaml`. `npm ci`/`npm run build` não foram concluídos: registry npm indisponível e cache sem `yallist@3.1.1`. Compose/Mailpit real, navegador e Google com credenciais reais não foram executados e permanecem para M1.6.

## M2 — Projetos, titularidade inicial e Comunidade 1:1

**Objetivo:** criar projetos privados cuja fronteira de dados é o próprio Project.

**Dependências:** M1; modelo Project-first e estratégia de migration aprovados.

**Escopo funcional:** listar projetos do usuário; criar projeto privado; criador como titular inicial; flags independentes `require_master`/`require_po`; criar Comunidade 1:1; fluxo de rascunho quando existe Master ativo e falta PO obrigatório distinto; ativação sem Jira quando governança estiver válida.

**Escopo técnico:** Project/Community; status de lifecycle; transação atômica de criação; unique de Community por Project; `created_by` imutável; `ownership_holder_id` separado; Jira opcional sem habilitar tickets.

**Entidades:** Project, Community, UserAccount, ProjectMembership inicial, ProjectAuditEvent, opcional JiraProjectBinding.

**Endpoints esperados:** `GET /me/projects`, `POST /projects`, `GET /projects/{id}`, `PATCH /projects/{id}`, `GET /projects/{id}/community`.

**Interfaces esperadas:** lista/vazio de projetos; formulário de criação; estado draft/active; resumo de requisitos Master/PO; informação de integração Jira ausente.

**Testes obrigatórios:** isolamento por projeto; transação rollback não deixa Project sem Community; duplicação de Community falha; `require_master=false` sem Master é permitido; `require_po=true` sem Master permite PO único do criador; Master ativo + PO obrigatório distinto deixa projeto draft; desativar `require_po` antes da ativação exige revalidar tudo; criação/ativação sem Jira.

**Critérios de aceite:** toda criação válida gera exatamente um Project e uma Community; Project privado sem membership não aparece; criador/titular são definidos corretamente; Jira não é requisito; status de PO e Master são separados.

**Bloqueios:** estratégia física de migração Organization→Project; ADR da estratégia de isolamento (RLS somente se aprovada); estados e transições de Project/criação/ativação; fechamento de G-M2-01 e G-M2-02. Esses itens são gates de M2, não de M1.

**Evidências:** schema diff; constraints; teste concorrente de criação; API tests; consulta a `/me/projects` com múltiplas contas.

---

## M3 — Memberships, papéis e convites

**Objetivo:** permitir entrada e administração de membros por projeto, com Master/PO/Dev/Guest e convite seguro.

**Dependências:** M2; parâmetros de rate limiting e mecanismos de verificação de e-mail definidos no M1.

**Escopo funcional:** membership por projeto; um papel por membro/projeto; papel Master/PO/Dev/Guest; convites com 7 dias e uso único; revogação; reenvio com novo token; Guest com grants individuais e deny-by-default.

**Escopo técnico:** ProjectMembership; ProjectInvitation; GuestPermissionGrant; índices parciais; token hash-only; locks no aceite; idempotência; policy central de autorização.

**Entidades:** ProjectMembership, ProjectInvitation, GuestPermissionGrant, ProjectAuditEvent, UserAccount.

**Endpoints esperados:** `GET /projects/{id}/members`, `POST /projects/{id}/invites`, `POST /invites/{token}/accept`, `POST /projects/{id}/invites/{invite_id}/revoke`, `POST /projects/{id}/invites/{invite_id}/resend`, `PATCH /projects/{id}/members/{membership_id}`, `GET/PATCH /projects/{id}/members/{membership_id}/guest-grants`.

**Interfaces esperadas:** lista de membros, formulário de convite, estado pendente/aceito/revogado/expirado, gestão de papel, configuração de grants Guest.

**Testes obrigatórios:** convite válido, expirado, revogado, token alterado, replay, reenvio invalida token anterior, destinatário divergente, e-mail não verificado, duas aceitações concorrentes, duplicate membership, Guest com/sem cada grant, mudança de role e tentativa de auto-elevação.

**Critérios de aceite:** convite dura sete dias; token só é aceito uma vez; membership só ativa após aceite válido e e-mail verificado; reenvio sempre muda token; grants Guest são explicitamente concedidos; nenhum role é global.

**Bloqueios:** não permitir role/estado incompatível com cardinalidades; matriz de permissões de Guest precisa ser aplicada exatamente; verificação de e-mail precisa estar ativa.

**Evidências:** testes de API concorrentes; auditoria; DB constraints; matriz de autorização testada em positivo e negativo.

---

## M4 — Transferências e governança

**Objetivo:** garantir mudança formal de titularidade/Master e estados distintos de governança.

**Dependências:** M2 e M3; parâmetros operacionais de recuperação excepcional de Master fechados antes de expor esse fluxo.

**Escopo funcional:** transferência de titularidade com destino membro ativo e aceite formal; transferência de Master com aceite; `governance_limited` quando Master obrigatório ausente; ausência permitida quando Master opcional; ausência de PO obrigatório em estado próprio; Modo Solo sem grants adicionais; recuperação excepcional de Master com verificação reforçada.

**Escopo técnico:** comandos transacionais com `SELECT FOR UPDATE`; tabela de oferta/transferência; estados separados de Master/PO; eventos de auditoria; notifications/outbox; concorrência e idempotência.

**Entidades:** OwnershipTransfer, ProjectMembership, Project, ProjectAuditEvent, MasterRecoveryRequest (nome conceitual).

**Endpoints esperados:** `POST /projects/{id}/ownership-transfers`, `POST /ownership-transfers/{id}/accept`, `POST /projects/{id}/master-transfers`, `POST /projects/{id}/master-recovery`, endpoint read-only de status de governança.

**Interfaces esperadas:** oferta pendente/aceite/recusa/expiração; painel de governança; explicação de ações bloqueadas; fluxo excepcional com step-up.

**Testes obrigatórios:** titularidade para membro ativo apenas; aceite explícito; destinatário não membro recusado; transferência não altera role; titular anterior perde poderes; titular não membro não lê conteúdo; Master/PO nunca iguais; dois Masters concorrentes; ausência Master opcional; `governance_limited`; PO ausente bloqueia só operações dependentes do PO; modo Solo mantém role/permissões formais.

**Critérios de aceite:** titularidade e Master separados; toda transferência auditada e atômica; não existe promoção automática; PO e Master têm estados diferentes; parâmetros de recuperação estão documentados/aprovados.

**Bloqueios:** parâmetros D-08 abertos para o fluxo excepcional de recuperação; impossibilidade de provar atomicidade; ausência de política clara de continuidade para PO ausente. D-08 não bloqueia M1 nem os milestones anteriores que não exponham esse fluxo.

**Evidências:** testes de concorrência PostgreSQL; trilhas de auditoria antes/depois; matriz de transição; aprovação humana da política de recuperação.

---

## M5 — Times e permissões por recurso

**Objetivo:** criar times dentro de cada Project e garantir participação coerente sem introduzir líder de time.

**Dependências:** M3 e M4; modelo Team/TeamMembership project-first.

**Escopo funcional:** Master cria/edita/arquiva time; pessoa membro elegível pode participar de vários times do mesmo projeto; Guest não administra times; PO não administra times; sem cargo de líder.

**Escopo técnico:** Team.project_id direto; TeamMembership liga Team e ProjectMembership; FK composta garante mesmo Project; política central de acesso.

**Entidades:** Team, TeamMembership, Project, ProjectMembership, ProjectAuditEvent.

**Endpoints esperados:** `GET /projects/{id}/teams`, `POST /projects/{id}/teams`, `PATCH /projects/{id}/teams/{team_id}`, `POST /projects/{id}/teams/{team_id}/members`, `DELETE /projects/{id}/teams/{team_id}/members/{membership_id}`.

**Interfaces esperadas:** gestão de times, composição, status de membership e feedback de permissões.

**Testes obrigatórios:** time de projeto A não pode receber membership B; membro pode participar de múltiplos times A; membership suspensa não pode entrar; Guest não lista composição restrita nem gerencia; PO não administra; alteração de time é auditada; ids de time adulterados não passam.

**Critérios de aceite:** Team pertence diretamente a Project; TeamMembership só referencia membro do mesmo projeto; nenhum papel de líder foi criado; permissões são verificadas no backend.

**Bloqueios:** FK composta ausente; regra de elegibilidade do Dev não aplicada; queries sem project scope.

**Evidências:** constraints e testes PostgreSQL; casos negativos entre projetos; audit events.

---

## M6 — Ciclo de vida dos projetos

**Objetivo:** oferecer arquivamento, exclusão lógica e restauração sem purga automática.

**Dependências:** M2 e M4; política de retenção/exportação definitiva continua futura e não pode ser inventada.

**Escopo funcional:** somente titular atual arquiva, marca exclusão lógica e restaura; projeto arquivado sai da lista de ativos; excluído bloqueia operações de escrita comuns; restauração revalida estado e governança; não apagar definitivamente dados nesta fase.

**Escopo técnico:** estados explícitos; timestamps/atores; transições transacionais; Comunidade acompanha lifecycle; acesso de leitura pós-arquivamento deve ser alinhado à matriz; sem job de purge.

**Entidades:** Project, Community, ProjectLifecycleEvent, OwnershipTransfer, ProjectAuditEvent.

**Endpoints esperados:** `POST /projects/{id}/archive`, `POST /projects/{id}/soft-delete`, `POST /projects/{id}/restore`, `GET /me/projects` com filtro de status.

**Interfaces esperadas:** ação de arquivamento/exclusão lógica, confirmação reforçada, lista de arquivados e recuperação.

**Testes obrigatórios:** não titular não pode executar; titular sem membership não lê conteúdo; arquivar é idempotente; soft delete não purga; restore só titular; restore de projeto sem condições de governança mostra bloqueio claro; Comunidade não fica órfã.

**Critérios de aceite:** nenhuma purga automática; ações de lifecycle auditadas; titularidade é condição para operar; restauração coerente com governança; datas/estados persistem.

**Bloqueios:** qualquer rotina que apague registros/objetos definitivamente; ambiguidade em retenção; falha de autorização do titular.

**Evidências:** migration e testes; prova de que não há job purge; eventos auditados; teste de restore.

---

## M7 — Segurança, isolamento e auditoria

**Objetivo:** provar que o Project é a fronteira real de dados em todos os caminhos de acesso.

**Dependências:** M1–M6; ADR de isolamento aprovada; infraestrutura de PostgreSQL/worker e estratégia de cache/storage definidas. RLS só é dependência/controle quando adotada explicitamente pela ADR.

**Escopo funcional:** enforcement de permissões, isolamento de endpoints, cache, anexos e jobs; auditoria de identidade/governança; administração global separada.

**Escopo técnico:** autorização na aplicação e constraints/FKs compostas; isolamento no banco conforme ADR. Se RLS for adotada: `app.project_id` transaction-local, roles DB mínimas e `FORCE RLS`; em qualquer alternativa, worker context, logs redigidos, outbox, idempotência e testes de concorrência.

**Entidades:** todas as project-scoped, ProjectAuditEvent, PlatformSecurityEvent, OutboxJob.

**Endpoints esperados:** consultas de auditoria com scope próprio; endpoint de contexto de capacidades; health e status operacionais sem conteúdo privado. Nenhum endpoint global de leitura irrestrita.

**Interfaces esperadas:** trilha de auditoria autorizada; estados de governança; mensagens de acesso negado sem vazamento.

**Testes obrigatórios:** toda ameaça TM-01 a TM-22 aplicável; PostgreSQL real; conexão pooled alternando projetos; worker; cache; storage; admin global; IDOR; role escalation; tokens replay; OIDC; concurrency; segredo em logs.

**Critérios de aceite:** zero acesso cruzado nos casos de aceite; RLS (se adotado) ativa no runtime com role não-owner; worker não tem bypass geral; logs/erros não revelam segredos; threat model atualizado com risco residual aceito.

**Bloqueios:** qualquer falha crítica aberta; policy RLS incompleta ou DB role com `BYPASSRLS` se RLS tiver sido adotada; job sem project context; migration fresh/upgrade divergente.

**Evidências:** saída dos testes de integração PostgreSQL; migration logs; relatório de threat model; diff de policies; CI verde; revisão de segurança.

---

## M8 — Seleção e troca de projetos no frontend

**Objetivo:** permitir que a conta escolha e troque contexto entre projetos sem vazar dados entre eles.

**Dependências:** M1–M7; API de `/me/projects` e contexto de capacidades estabilizada.

**Escopo funcional:** lista de projetos acessíveis; empty state; seleção; troca; estados de acesso e lifecycle; revogação de membership refletida.

**Escopo técnico:** rotas/contexto Project-first; API client autenticado; cache query keys por project_id; cancelamento de requests e limpeza de caches na troca; capabilities derivadas do backend.

**Entidades/contratos:** UserAccount, ProjectMembership, Project, ProjectContext/Capabilities.

**Endpoints esperados:** `GET /me/projects`, `GET /projects/{id}/context` e endpoints de detalhe permitidos.

**Interfaces esperadas:** seletor de projeto; lista/cartões; estado de nenhum projeto; contexto ativo no layout; estados draft/archived/deleted/governance-limited/PO ausente/Jira não associado.

**Testes obrigatórios:** usuário com vários projetos e papéis diferentes; trocar A→B limpa cache A; requisição pendente A termina depois da troca sem sobrescrever B; remover membership enquanto sessão ativa; URL adulterada; UI tenta mostrar botão não permitido; API segue negando.

**Critérios de aceite:** usuário só seleciona projetos autorizados; troca atualiza todo o contexto; nenhuma informação privada anterior permanece visível; UI espelha capabilities da API sem substituir backend.

**Bloqueios:** endpoints que confiam em `X-Organization-ID`; cache sem project key; rota com project id não validado; falta de testes de revogação.

**Evidências:** testes de componentes/integrados; gravação/screenshot de fluxos de troca; logs de API; CI verde.

---

## Gate final da Fase 1

A Fase 1 só pode ser concluída quando M1–M8 tiverem sido aceitos individualmente, todas as constraints e migrations forem reproduzíveis, o threat model não tiver riscos críticos abertos, a separação Organization→Project estiver efetiva no runtime e a bateria completa de CI tiver passado como checkpoint final. A aprovação do mantenedor é obrigatória. M1 está em execução (M1.0 validado localmente; M1.1 implementado na cópia de trabalho). A aprovação de um milestone não representa aprovação automática dos posteriores.
