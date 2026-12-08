# Plano de execução por milestones — Fase 1 Vulpeswork V1.2

- **Versão:** 1.2
- **Estado:** plano técnico proposto para revisão; não autoriza iniciar a Fase 1
- **Especificação de arquitetura:** [`../architecture/especificacao-tecnica-fase-1-v1.2.md`](../architecture/especificacao-tecnica-fase-1-v1.2.md)
- **Threat model:** [`../architecture/threat-model-fase-1-v1.2.md`](../architecture/threat-model-fase-1-v1.2.md)

## Regras de execução

- Implementar um milestone por vez, com branch/PR e evidência própria.
- Não avançar quando um milestone anterior tiver invariantes ou testes de segurança pendentes.
- Manter a Fase 1 limitada à fundação multi-projeto. Tickets completos, workflow Jira, comunicação completa, integrações GitHub de escrita, alertas avançados e dashboards permanecem em fases futuras.
- Toda operação protegida é autorizada no backend. Frontend não é barreira.
- Toda migration deve funcionar em PostgreSQL; SQLite pode apoiar unit tests, mas não comprova RLS nem concorrência PostgreSQL.
- As decisões de produto aprovadas não são reabertas por conveniência; parâmetros técnicos ainda não definidos são gates.
- Os endpoints são contratos esperados/ilustrativos até a aprovação da especificação técnica.

---

## M1 — Identidade e autenticação

**Objetivo:** entregar conta global segura, com autenticação local e Google, verificação de e-mail, recuperação e sessão revogável.

**Dependências:** aprovação da especificação e threat model; ADR de sessão; configuração segura de SMTP/URL de callback; congelamento da baseline Alembic antes de alterar models.

**Escopo funcional:** cadastro por e-mail e senha; login/logout; verificação de e-mail; login Google; associação explícita de identidades; recuperação de conta; consulta/revogação de sessão; desativação de conta.

**Escopo técnico:** `UserAccount`, `ExternalIdentity`, `UserSession`, tokens de verificação/reset; hashing de senha; OIDC Authorization Code + PKCE/state/nonce; cookie seguro/CSRF ou contrato alternativo aprovado; rate limiting; anti-enumeração; logs redigidos.

**Entidades:** UserAccount, ExternalIdentity, UserSession, EmailVerification, PasswordReset, PlatformSecurityEvent.

**Endpoints esperados:** `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `POST /auth/logout-all`, `GET /auth/session`, `POST /auth/email/verify`, `POST /auth/email/resend`, `POST /auth/password/forgot`, `POST /auth/password/reset`, `GET /auth/google/start`, `GET /auth/google/callback`.

**Interfaces esperadas:** cadastro/login; verificação de e-mail; recuperação; feedback neutro para e-mail inexistente; associação de conta; estado de sessão.

**Testes obrigatórios:** hash de senha; login correto/incorreto; enumeração; rate limits; reset/verify expirado/replay; revogação; cookie flags e CSRF; OIDC com state/nonce/issuer/audience incorretos; associação sem e-mail verificado; sessão após desativação.

**Critérios de aceite:** conta é global; e-mail normalizado único; sessão não persiste token em claro; tokens são single-use e hash-only; usuário não consegue associar identidade de terceiro; logout/reset revoga sessão; CI executa testes sem segredos reais.

**Bloqueios:** falta de SMTP/redirect URLs; parâmetros de sessão/reset/rate limit não definidos; baseline de migration não congelada; falta de mecanismo aprovado para linking.

**Evidências:** migrations fresh/upgrade; testes de API; logs sem segredo; fluxo OIDC em ambiente de teste; CI verde.

---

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

**Bloqueios:** decisão de lifecycle status names; constraints/trigger e transações; estratégia de migração Organization→Project; inconsistência no vínculo 1:1 Community.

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

**Bloqueios:** qualquer parâmetro D-08 aberto; impossibilidade de provar atomicidade; ausência de política clara de continuidade para PO ausente.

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

**Dependências:** M1–M6; ADR de RLS aprovado; infraestrutura de PostgreSQL/worker e estratégia de cache/storage definidas.

**Escopo funcional:** enforcement de permissões, isolamento de endpoints, cache, anexos e jobs; auditoria de identidade/governança; administração global separada.

**Escopo técnico:** híbrido aplicação + RLS recomendado; `app.project_id` transaction-local; roles DB mínimas; `FORCE RLS`; FKs compostas; índices; worker context; logs redigidos; outbox e idempotência; testes de concorrência.

**Entidades:** todas as project-scoped, ProjectAuditEvent, PlatformSecurityEvent, OutboxJob.

**Endpoints esperados:** consultas de auditoria com scope próprio; endpoint de contexto de capacidades; health e status operacionais sem conteúdo privado. Nenhum endpoint global de leitura irrestrita.

**Interfaces esperadas:** trilha de auditoria autorizada; estados de governança; mensagens de acesso negado sem vazamento.

**Testes obrigatórios:** toda ameaça TM-01 a TM-22 aplicável; PostgreSQL real; conexão pooled alternando projetos; worker; cache; storage; admin global; IDOR; role escalation; tokens replay; OIDC; concurrency; segredo em logs.

**Critérios de aceite:** zero acesso cruzado nos casos de aceite; RLS (se adotado) ativa no runtime com role não-owner; worker não tem bypass geral; logs/erros não revelam segredos; threat model atualizado com risco residual aceito.

**Bloqueios:** qualquer falha crítica aberta; policy RLS incompleta; DB role com `BYPASSRLS`; job sem project context; migration fresh/upgrade divergente.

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

A Fase 1 só pode ser concluída quando M1–M8 tiverem sido aceitos individualmente, todas as constraints e migrations forem reproduzíveis, o threat model não tiver riscos críticos abertos e a separação Organization→Project estiver efetiva no runtime. A aprovação do mantenedor é obrigatória. A aprovação desta Pré-Fase 1, deste plano ou dos documentos não equivale à autorização para iniciar M1.
