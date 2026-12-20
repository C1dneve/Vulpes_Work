# Especificação técnica da Fase 1 — Fundação multi-projeto Vulpeswork V1.2

- **Versão:** 1.2
- **Preparada em:** 08/12/2026
- **Estado:** Fase 1 autorizada em 17/12/2026; M1.0 e M1.1 validados pelo mantenedor; M1.2 implementado na cópia de trabalho, aguardando validação PostgreSQL concorrente específica
- **Fonte normativa de produto:** [`../DOCUMENTO_GERAL.md`](../DOCUMENTO_GERAL.md)
- **Decisões:** [`../decisions/registro-decisoes-produto-v1.2.md`](../decisions/registro-decisoes-produto-v1.2.md)
- **Domínio conceitual:** [`modelo-dominio-alvo-v1.2.md`](modelo-dominio-alvo-v1.2.md)
- **Permissões:** [`matriz-permissoes-v1.2.md`](matriz-permissoes-v1.2.md)
- **Fluxos:** [`fluxos-governanca-v1.2.md`](fluxos-governanca-v1.2.md)
- **Threat model:** [`threat-model-fase-1-v1.2.md`](threat-model-fase-1-v1.2.md)

> A Fase 1 foi autorizada pelo mantenedor em 17/12/2026; M1 está em execução. Esta especificação é referência normativa de produto e técnica, mas não substitui evidências de implementação. M1.0 e M1.1 foram validados pelo mantenedor; M1.2 está implementado na cópia de trabalho, com suíte local verde e integração PostgreSQL concorrente aguardando execução pelo mantenedor. Recomendações técnicas não se tornam requisitos de produto sem ADR; cada milestone possui seus próprios critérios. O CI completo é checkpoint de encerramento da Fase 1, não bloqueio entre milestones.

---

## 1. Objetivo, escopo e princípios

A Fase 1 estabelece a fundação multi-projeto: identidade global, autenticação, projetos privados, titularidade, comunidade 1:1, memberships, papéis, convites, times, governança, ciclo de vida, isolamento, auditoria e seleção de projeto no frontend.

Não entrega o fluxo funcional completo de tickets/revisão (Fase 2), comunicação completa (Fase 4), operações GitHub (Fase 5), automações e dashboards avançados (Fases 6–7) nem o assistente inteligente (Fase 8). A Fase 1 deve preservar os limites de produto e não antecipar esses módulos.

Princípios técnicos:

1. Project é a fronteira de autorização e dados; Organization/tenant do código existente é legado técnico.
2. Autorização obrigatória no backend, com defesa em profundidade no PostgreSQL e nas relações/FKs.
3. Identidade global não carrega papel de projeto; papéis pertencem a `ProjectMembership`.
4. Operações de governança com cardinalidade ou titularidade usam transação, lock e auditoria.
5. A interface oferece contexto e feedback, mas nunca é autoridade de permissão.
6. Migrações são explícitas, sequenciais, reproduzíveis e verificadas em PostgreSQL real.
7. Não adotar microsserviços nem infraestrutura complexa sem necessidade demonstrada.

## 2. Arquitetura-alvo

### 2.1 Estilo e camadas

Manter **Modular Monolith + MVC adaptado + Feature-First**.

```text
HTTP Router / Controller
        │ valida formato, autenticação e contexto
        ▼
Application Service / Use Case
        │ orquestra transação e políticas
        ├──────────────► Domain Policy (regras puras)
        │
        ▼
Repository / Persistence Adapter
        │ SQLAlchemy e consultas escopadas
        ▼
PostgreSQL (constraints + isolamento definido por ADR; RLS é proposta técnica)
```

Direção de dependência permitida:

- `router` → `service`/use case → `domain` e interfaces de repositório.
- `repository` → ORM, SQLAlchemy e banco.
- `domain` não importa FastAPI, HTTP, SQLAlchemy nem código de infraestrutura.
- `schemas` descrevem contratos de entrada/saída; não substituem autorização.
- `integrations` depende de portas; seleção de adaptador real/fake ocorre na composição.
- Módulos não consultam tabelas privadas de outras features diretamente. Exponham serviços, contratos ou eventos internos.

Não é obrigatório criar uma camada/classe por arquivo ou abstração para toda função. Organizar por feature, mantendo separação onde existir responsabilidade real.

### 2.2 Módulos sugeridos

| Feature/módulo | Responsabilidade | Entidades principais | Não deve assumir |
|---|---|---|---|
| `identity` | Conta global, credenciais, identidades externas, verificação, sessão e recuperação | `UserAccount`, `ExternalIdentity`, `UserSession`, `EmailVerification`, `PasswordReset` | Papel de projeto ou membership implícita |
| `projects` / `workspace` | Projeto, configuração, estado, Comunidade 1:1 e contexto de projeto | `Project`, `Community`, `ProjectPreference` | Ser tenant empresarial ou agrupador de projetos |
| `memberships` | Membership, papéis, grants Guest e elegibilidade | `ProjectMembership`, `GuestPermissionGrant` | Autorizar só pela presença de um ID no frontend |
| `invitations` | Convites, tokens, aceite, revogação e reenvio | `ProjectInvitation` | Criar membership antes do aceite válido |
| `teams` | Times e participação em times do projeto | `Team`, `TeamMembership` | Papel de líder de time |
| `governance` | Titularidade, transferência Master, recuperação excepcional, estados e lifecycle | `OwnershipTransfer`, `MasterRecovery`, `ProjectLifecycleEvent` | Misturar titularidade com Master ou PO |
| `integrations` | Binding Jira, múltiplos repositórios GitHub e credenciais | `ProjectIntegration`, `JiraProjectBinding`, `GitHubRepositoryBinding` | Tornar Jira requisito de criação/ativação |
| `audit` | Eventos de auditoria do projeto e eventos globais de segurança | `ProjectAuditEvent`, `PlatformSecurityEvent` | Registrar tokens, senhas ou segredos |
| `system` | Bootstrap limitado, outbox/jobs, health, limites operacionais | `BootstrapState`, `OutboxJob`, `WorkerHeartbeat` | Bypass global de dados privados |

O nome físico dos módulos pode seguir a árvore atual, desde que a fronteira de responsabilidade fique explícita. Uma separação em mais módulos só deve ocorrer quando reduzir acoplamento real.

### 2.3 Frontend

React + TypeScript + Vite, organizado por feature. Responsabilidades:

- `app/`: roteamento, providers e composição da aplicação.
- `features/auth/`: formulários e estados de autenticação.
- `features/projects/`: lista, criação e seleção/troca de projeto.
- `features/members/`, `features/teams/`, `features/governance/`: telas dos milestones correspondentes.
- `shared/api/`: cliente HTTP tipado, tratamento de erros e contratos comuns.
- `shared/components/` e `shared/styles/`: componentes realmente reutilizáveis, tokens e CSS global.

A UI deve tratar `401`, `403`, projeto arquivado, rascunho, `governance_limited` e ausência obrigatória de PO como estados distintos. Dados/caches de um projeto devem ser descartados ou segregados ao trocar de projeto. Guardas de rota são UX, nunca controle de segurança.

## 3. Modelo de domínio-alvo

Os nomes abaixo são conceituais e podem ser adaptados à convenção SQLAlchemy. Campos de auditoria (`created_at`, `updated_at`) são omitidos nas tabelas quando repetitivos.

### 3.1 Entidades centrais

| Entidade | Campos conceituais | Regras e cardinalidades |
|---|---|---|
| `UserAccount` | `id`, `email_normalized`, `email_verified_at`, `password_hash` opcional, `display_name`, `status` | E-mail normalizado único; conta global; credencial de senha pode ser nula quando a conta usa identidade externa e conclui os requisitos de segurança |
| `ExternalIdentity` | `id`, `user_id`, `provider`, `issuer`, `subject`, `linked_at` | Unique `(provider, issuer, subject)`; associação explícita e auditada; não armazenar ID token como credencial permanente |
| `UserSession` | `id`, `user_id`, `token_hash`, `created_at`, `expires_at`, `revoked_at`, metadados mínimos | Token bruto não persiste; hash único; revogação server-side; conta desativada invalida sessões |
| `Project` | `id`, `name`, `description`, `status`, `created_by`, `ownership_holder_id`, `require_master`, `require_po`, `governance_state` | Criador histórico imutável; titular atual independente; Projeto privado; estados de Master e PO não devem colapsar |
| `Community` | `id`, `project_id`, `name`, `status` | `project_id` único e obrigatório: exatamente uma Comunidade por Projeto |
| `ProjectMembership` | `id`, `project_id`, `user_id`, `role`, `status`, `joined_at`, `removed_at` | Unique `(project_id, user_id)`; um papel por pessoa/projeto; membership ativa necessária para acessar dados comuns do projeto |
| `GuestPermissionGrant` | `id`, `project_id`, `membership_id`, `resource`, `action`, `granted_by`, `revoked_at` | Aplicável apenas a Guest; deny-by-default; grant explícito, projeto e recurso limitados |
| `Team` | `id`, `project_id`, `name`, `status` | Time pertence diretamente a exatamente um Projeto; sem líder de time |
| `TeamMembership` | `id`, `project_id`, `team_id`, `project_membership_id`, `status` | Unique `(team_id, project_membership_id)`; FKs compostas impedem equipe e membro de projetos diferentes; múltiplos times por Dev são válidos |
| `ProjectInvitation` | `id`, `project_id`, `email_normalized`, `role`, `token_hash`, `expires_at`, `accepted_at`, `revoked_at`, `created_by` | Validade aprovada de sete dias; uso único; hash único; reenvio invalida o token anterior e cria outro; sem membership antes do aceite válido |
| `OwnershipTransfer` | `id`, `project_id`, `from_user_id`, `to_user_id`, `offered_at`, `accepted_at`, `status`, `audit_event_id` | Destinatário já deve ser membro ativo; aceite explícito; titular atual deve continuar elegível até concluir; não altera Master |
| `ProjectIntegration` | `id`, `project_id`, `provider`, `connection_id`, `status` | Credencial/connection pode ser separada do binding lógico; segredos cifrados e chave externa ao banco |
| `JiraProjectBinding` | `id`, `project_id`, `jira_instance_id`, `jira_project_id`, `jira_project_key`, `status` | No máximo um binding ativo por Projeto Vulpeswork e um Vulpeswork por projeto Jira; ausência permitida na criação/ativação; tickets desabilitados sem binding válido |
| `GitHubRepositoryBinding` | `id`, `project_id`, `repository_node_id`, `owner`, `name`, `permission_snapshot`, `status` | Um Projeto pode ter N repositórios; identidade por repositório, permissões e estado; política de compartilhamento do mesmo repositório entre projetos deve ser fechada no milestone de integração futura |
| `ProjectAuditEvent` | `id`, `project_id`, `actor_user_id` nullable, `action`, `resource_type`, `resource_id`, `occurred_at`, `correlation_id`, `metadata_redacted` | Imutável por aplicação comum; sempre escopado; sem token/segredo; actor pode ser sistema |
| `PlatformSecurityEvent` | `id`, `actor_user_id` nullable, `event_type`, `occurred_at`, `correlation_id`, `metadata_redacted` | Eventos globais de auth/bootstrap; separados da auditoria privada do projeto |
| `UserProjectPreference` | `id`, `project_id`, `user_id`, `key`, `value` | Unique `(project_id, user_id, key)`; somente preferência pessoal, nunca permissão |

### 3.2 Invariantes obrigatórias

1. A conta é global e pode participar de N projetos.
2. `Project` é a raiz de autorização; não existe `OrganizationMembership` no domínio-alvo.
3. Comunidade tem exatamente 1:1 com Projeto e não agrupa projetos.
4. `Team.project_id` referencia diretamente Project. `TeamMembership` só liga time e membership do mesmo projeto.
5. Uma conta tem um papel de projeto por membership: `master`, `po`, `dev` ou `guest`.
6. No máximo um Master ativo por projeto. Se `require_master=true` e o Master estiver ausente, usar estado `governance_limited`; se for opcional, a ausência é permitida.
7. Se `require_po=true`, deve haver exatamente um PO em governança válida. Master ativo e PO devem ser pessoas diferentes. Se `require_po=false`, cardinalidade é zero ou um; múltiplos POs não são permitidos.
8. A ausência de PO obrigatório depois da ativação tem estado/política própria: trabalho já autorizado pode continuar, operações dependentes de decisão do PO ficam bloqueadas; não converter automaticamente em `governance_limited`.
9. Modo Solo não é role, nem concede permissões extras; preserva as permissões do papel formal. A dispensa de revisão independente, se aplicável, é exceção explícita auditada. A entrada de segundo membro ativo encerra o modo.
10. `created_by`, `ownership_holder_id` e Master são responsabilidades independentes.
11. Transferência de titularidade exige membro ativo e aceite formal do destinatário. Não promove Master automaticamente.
12. Titularidade permite operações específicas do ciclo de vida, mas não membership/leitura do conteúdo automaticamente.
13. Guest só acessa informação/documentação/tickets/anexos/mensagens/comentários explicitamente concedidos; execução negada por padrão; administração, times, membership e auditoria completa negadas.
14. Jira é opcional para criar/ativar o Projeto; tickets só habilitam após binding válido.
15. Nenhum vínculo entre projetos é inferido por e-mail, empresa, organização ou domínio externo.

### 3.3 Cardinalidades e constraints

Constraints sugeridas no PostgreSQL:

- `UNIQUE (project_id, user_id)` em `project_memberships`.
- `UNIQUE (project_id)` em `communities`.
- `UNIQUE (project_id, normalized_name)` em `teams`.
- `UNIQUE (team_id, project_membership_id)` em `team_memberships`.
- `UNIQUE (project_id)` em `jira_project_bindings` para binding ativo; `UNIQUE (jira_instance_id, jira_project_id)` para impedir associação do mesmo Jira Project a mais de um Vulpeswork.
- `UNIQUE (provider, issuer, subject)` em `external_identities`.
- `UNIQUE (token_hash)` em sessões, convites, verificação e reset (tabelas distintas).
- Índices parciais únicos para no máximo um Master ativo e um PO ativo por projeto.
- FKs compostas incluem `project_id` nos dois lados para impedir referência cruzada mesmo quando os IDs individuais são válidos.
- Check constraints para enums/status e combinações coerentes; transições mais complexas são validadas por services e/ou triggers transacionais.

A cardinalidade condicional de PO/Master não pode ser garantida por um `CHECK` comum entre múltiplas linhas. **Proposta técnica:** serializar alterações de papéis com `SELECT ... FOR UPDATE` na linha Project e concluir a validação no mesmo commit; avaliar trigger de constraint diferida para reforçar `require_po`/`require_master` em estados ativos. Testes concorrentes devem provar ausência de dois POs/Masters e ausência de ativação inválida.

`ownership_holder_id` não deve ter FK composta obrigatória a `ProjectMembership`: a decisão de produto separa titularidade de membership e o titular pode manter só poderes mínimos. A transferência, entretanto, requer destino com membership ativa.

## 4. Identidade, autenticação e sessões

### 4.1 Cadastro e login local

Contrato aprovado para M1 (AUTH-01):

1. Receber e-mail, senha e nome; normalizar e validar e-mail.
2. Exigir senha de 12 a 128 caracteres; não truncar nem registrar senha.
3. Aplicar rate limiting persistente e resposta anti-enumeração.
4. Persistir senha com Argon2id por biblioteca madura; nunca usar criptografia reversível ou texto puro.
5. Criar token de verificação aleatório de uso único, válido por 24 horas, e persistir somente seu hash.
6. Enviar verificação por e-mail; não criar sessão autenticada antes da verificação.
7. Login compara hash com a biblioteca apropriada, valida estado da conta e e-mail verificado e cria sessão server-side.

Limites aprovados: 5 falhas por combinação conta/IP e 20 tentativas por IP em 15 minutos; 3 solicitações de recuperação por e-mail por hora; reenvio de verificação com intervalo mínimo de 60 segundos e máximo de 3 por hora; 5 cadastros por IP por hora. A recuperação gera token de uso único válido por 30 minutos. O sistema aplica atrasos progressivos quando apropriado e não bloqueia contas permanentemente. Recuperação e cadastro respondem de forma neutra para evitar enumeração. Os limites devem ser atômicos e compartilhados entre processos por persistência PostgreSQL.

### 4.2 Google OIDC e associação de contas

- Google é o único provedor externo do M1; usar Authlib com Authorization Code Flow e PKCE S256, `state` imprevisível e `nonce` validado.
- Validar assinatura, `iss`, `aud`, `exp`, `iat`, `nonce`, subject estável e `email_verified`; não implementar validação manual de JWT quando Authlib fornecer validação apropriada.
- Identidade externa identificada por `(provider, issuer, subject)`, com unicidade no banco, não apenas pelo endereço exibido.
- Não associar automaticamente por igualdade de e-mail. Conta local exige sessão autenticada e reautenticação por senha para associação explícita; verificar que a identidade externa não pertence a outra conta e registrar auditoria.
- Para nova identidade Google, exigir e-mail verificado, criar conta global e ExternalIdentity, sem Organization automática.
- Prevenir open redirect na URL de retorno e não devolver access token OIDC como sessão de aplicação.

O contrato de linking e seus testes estão registrados em [ADR-003](../decisions/adr-003-google-oidc-linking.md).

### 4.3 Sessão e browser

A base atual já armazena hash de token de sessão e expiração/revogação. **Contrato aprovado para M1:** sessão opaca de alta entropia, persistência somente do hash, cookie `HttpOnly`, `Secure` em produção e `SameSite=Lax`, com `Path=/` e sem `Domain` por padrão. Não colocar token de sessão em `localStorage`, `sessionStorage`, URL ou JavaScript.

- Expiração por inatividade de 12 horas e absoluta de 7 dias; renovação controlada não pode ultrapassar a absoluta.
- Logout revoga sessão atual; logout-all revoga todas as sessões ativas. Reset de senha e desativação/bloqueio invalidam sessões conforme política.
- CSRF: token sincronizador vinculado à sessão, header `X-CSRF-Token` em métodos mutáveis e validação de `Origin`/`Referer` contra allowlist explícita. `SameSite=Lax` é defesa complementar.
- Cookies e headers nunca entram em logs; páginas/fluxos com tokens temporários usam `Cache-Control: no-store` e `Referrer-Policy: no-referrer` quando aplicável.
- A API suporta consulta, revogação por sessão e logout global da conta.

O contrato está registrado em [ADR-002](../decisions/adr-002-sessao-cookie-csrf.md).

### 4.4 Recuperação e verificação

- Tokens de verificação e recuperação são de uso único, armazenados como hash e invalidados após consumo ou reenvio correspondente.
- Verificação expira em 24 horas; recuperação expira em 30 minutos. Tokens antigos são revogados quando um novo token correspondente é emitido.
- Mensagens públicas são neutras: não confirmar se um e-mail está cadastrado; respostas não revelam estado da conta.
- Revogar todas as sessões após redefinição de senha e eventos de segurança que exijam reautenticação.
- Limites persistentes e valores exatos constam em AUTH-01; o mecanismo PostgreSQL atômico está registrado em [ADR-004](../decisions/adr-004-rate-limiting-identidade.md). Não inferir validade de convite para reset de senha.

## 5. Projetos, comunidade e memberships

### 5.1 Criação de projeto

- Conta autenticada e e-mail verificado podem solicitar criação.
- A criação é uma única transação que grava Project, titular inicial, membership(s) inicial(is), Comunidade 1:1 e evento de auditoria.
- `created_by` permanece imutável; `ownership_holder_id` começa no criador.
- `require_master` e `require_po` são flags independentes.
- Sem Master ativo e `require_po=true`, o criador pode ser PO único e membro único; pode ativar se as demais condições forem válidas.
- Com Master ativo e `require_po=true` sem PO distinto, criar/persistir Project + Community em rascunho; não ativar até aceite do convite e atribuição efetiva de PO distinto, ou desativar `require_po` antes de ativar e revalidar os requisitos.
- Jira não é requisito de criação nem ativação.

### 5.2 Membership e papéis

- Uma membership por `(project_id, user_id)`.
- Um papel por membership. Alteração de papel é transação de domínio e evento auditado.
- `active` é pré-requisito de acesso ao conteúdo normal do projeto.
- Suspensão/remoção revoga imediatamente o acesso, invalida caches/sessões contextuais e impede emissão de URL de anexos.
- Se PO obrigatório ficar ausente após ativação, gravar estado específico e aplicar política aprovada de continuidade; não parar automaticamente todo trabalho já autorizado.
- Se Master obrigatório ficar ausente, `governance_limited` bloqueia operações exclusivas de Master, mantém acesso individual permitido e gera evento/alerta.

### 5.3 Guest

A concessão é granular e por projeto. A matriz aprovada é:

| Recurso | Política |
|---|---|
| Informações gerais | Conforme autorização |
| Documentação | Leitura conforme autorização |
| Tickets | Leitura conforme autorização |
| Anexos | Somente com autorização |
| Mensagens | Somente canais autorizados |
| Comentários | Somente com autorização |
| Execução de tarefas | Negada por padrão |
| Administração | Negada |
| Times e memberships | Negada |
| Auditoria completa | Negada |

**Implementação recomendada:** grants allowlist com `project_id`, `membership_id`, recurso e ação; ausência de grant significa deny. Não usar papel Guest como permissão ampla. O Guest não administra grants nem altera sua própria permissão. Alterações e revogações devem ser auditadas.

## 6. Convites

Regras aprovadas:

- Válidos por sete dias.
- Token aleatório, de uso único; persistir somente hash.
- Revogação possível antes do aceite.
- Reenvio emite novo token e invalida o anterior.
- Rate limiting e proteção contra abuso.
- Membership somente é criada/ativada após aceite válido, token vigente, não revogado, e verificação do e-mail/conta destinatária.
- Convite vinculado a um Projeto e a uma ação/papel explicitamente aprovado.

Validações transacionais no aceite:

1. Bloquear a linha do convite (`FOR UPDATE`).
2. Validar token hash, estado, expiração, revogação e e-mail verificado coincidente.
3. Validar que role e projeto ainda admitem a operação (cardinalidade, estado, governança).
4. Criar/ativar membership e grants Guest no mesmo commit.
5. Marcar convite aceito, invalidar token e registrar auditoria.
6. Uma segunda tentativa deve falhar sem duplicar membership nem side effect.

O convite não deve transportar grants alteráveis pelo destinatário. O Master define os grants antes do envio ou na atribuição autorizada posterior.

## 7. Titularidade, Master e governança

### 7.1 Transferência de titularidade

- Titularidade é independente do papel Master.
- Destinatário deve ser membro ativo do mesmo projeto no momento da conclusão.
- Destinatário deve aceitar formalmente.
- Titular atual continua titular até aceite e conclusão transacional.
- Não promover destinatário a Master nem conceder leitura de conteúdo por ser titular.
- Titular anterior perde os poderes específicos após a transferência.
- Registrar oferta, aceite, ator, horário, origem/destino e resultado.

### 7.2 Transferência Master

- Novo Master aceita explicitamente.
- Nunca dois Masters ativos.
- Master e PO não podem ser a mesma pessoa.
- Validar papel e membership atuais no commit; usar lock do Project e atualização atômica.
- Auditar antes/depois e enviar notificações sem revelar dados a quem não tem acesso.

### 7.3 Estados distintos de governança

Não reduzir todas as situações a um `governance_status` ambíguo. Separar ao menos:

- Estado do projeto: `draft`, `active`, `archived`, `deleted` (nomes técnicos propostos, sem alteração de produto).
- Estado Master: normal / `governance_limited` quando Master é obrigatório e não há Master.
- Estado PO: PO obrigatório ausente após ativação; trabalhos já autorizados continuam, operações PO-dependent são bloqueadas.
- Modo Solo: condição operacional derivada do conjunto de membros ativos ou estado auditado equivalente; nunca papel nem grant adicional.

Nome físico de enums/colunas deve ser fechado no ADR antes da migration, preservando semântica aprovada.

### 7.4 Recuperação excepcional de Master

- Fluxo excepcional é separado da transferência normal.
- Titular atual é responsável por iniciar/designar conforme as regras de governança.
- Exigir verificação reforçada, evidências proporcionais, aprovação do processo e trilha de auditoria.
- Admin global não ganha acesso automático ao conteúdo privado.
- Parâmetros de inatividade prolongada, janela de espera, desafio e notificações precisam ser propostos e fechados no milestone de governança antes de implementar.
- Não promover automaticamente outro membro.

## 8. Times

- Team pertence diretamente a Project; não é subordinado à Community no modelo alvo.
- Pessoa pode pertencer a vários times do mesmo projeto.
- Não existe líder de time.
- Master administra criação/edição/desativação e memberships de time.
- Apenas membership ativa e elegível do projeto pode entrar no time. Se a regra aprovada de composição for Dev, validar role `dev`; Guest/PO/Master não recebem membership de time por inferência.
- A atribuição combinada time + Dev exige que Dev seja membro ativo do time no mesmo projeto. A funcionalidade de atribuição de tickets é Fase 2; nesta fase especificar entidades e autorização sem antecipar o workflow.

## 9. Jira, GitHub e credenciais

### 9.1 Jira

- Criar/ativar projeto sem Jira é permitido.
- Ticket management fica desabilitado até binding válido.
- Quando ligado, um projeto Vulpeswork associa-se a exatamente um Jira Project; um Jira Project a no máximo um Vulpeswork Project.
- Jira Cloud primeiro; Data Center fora desta fase.
- Jira é fonte oficial para campos nativos de tickets; Vulpeswork mantém governança e workflow próprios.
- Vínculo e credenciais são recursos diferentes. Um credential connection pode ser reusado por vários bindings somente se a autorização da conta/integration permitir; nunca inferir que o projeto tem acesso por compartilhar uma conexão.

### 9.2 GitHub

- Um Projeto aceita múltiplos GitHub repositories.
- Cada binding identifica de modo estável o repositório remoto, owner, permissões e estado.
- GitHub App é direção de avaliação, ainda sem escopos finais aprovados.
- Toda escrita futura exige autorização explícita e evento auditável; sugerir comando/texto é distinto de executar escrita.
- Não implementar endpoints/integrações GitHub funcionais como parte da Fase 1.

### 9.3 Armazenamento de credenciais

- Não armazenar segredo em texto puro.
- Manter chave de cifragem fora do banco, com keyring e rotação testada.
- Não retornar valor secreto a GET/JSON/logs.
- `connection_id` não equivale a autorização para qualquer projeto.

## 10. Ciclo de vida do projeto

- Apenas titular atual pode arquivar, excluir logicamente ou restaurar.
- Arquivar retira da lista de ativos e mantém acesso de leitura/auditoria conforme regras específicas.
- Exclusão lógica marca estado e bloqueia operações de escrita normais; restauração reativa conforme validação de titularidade e governança.
- Comunidade 1:1 acompanha o projeto.
- Não existe purga automática de dados.
- Exclusão definitiva, retenção, exportação e prazos de recuperação são uma política posterior; não inserir prazo artificial nem apagar dados só porque o projeto foi marcado `deleted`.
- Toda ação deve ser auditada e segura contra repetição/concor­rência.

## 11. Auditoria, eventos e operações assíncronas

Eventos mínimos: cadastro/verificação/login/logout/falha relevante, associação OIDC, convite criado/reenviado/revogado/aceito/expirado, membership criada/alterada/suspensa/removida, role/grant atualizado, transferência de titularidade/Master, mudança de governança, archive/soft-delete/restore, alterações de integration, ação de bootstrap e operação administrativa global.

Cada evento deve ter identificador, timestamp UTC, actor (nullable para sistema), project_id quando escopo projeto, ação, alvo, resultado, correlation/request id e metadados redigidos. Evitar payload de entidade inteira e qualquer segredo/token.

Side effects (e-mail, notificações, integração) devem ser executados após commit, preferencialmente via outbox transacional com idempotency key, tentativas limitadas, backoff e dead-letter/estado de falha consultável. Não enviar e-mail antes de persistir o estado de convite.

## 12. Estratégia de isolamento

### 12.1 Comparação

| Estratégia | Vantagens | Riscos/limites | Avaliação |
|---|---|---|---|
| Apenas filtros na aplicação | Simples, portátil e fácil de testar em unit tests | Um endpoint/consulta esquecida pode vazar; depende de disciplina em todo Repository | Insuficiente como única barreira para dados privados multi-projeto |
| Apenas PostgreSQL RLS | Defesa central no banco; filtros esquecidos ainda respeitam policy | Configuração de contexto, roles, jobs e pool é complexa; não substitui semântica de domínio; admin owner/BYPASSRLS pode contornar | Também insuficiente isoladamente |
| **Híbrida: autorização de aplicação + RLS + FKs compostas** | Defesa em profundidade; policy detecta consultas fora do escopo e FKs previnem relações cruzadas | Maior custo de desenho/testes e cuidado transacional | **Recomendação técnica** para PostgreSQL do Vulpeswork; exige ADR e prova de integração antes da implementação |

### 12.2 Contexto de request recomendado

1. Autenticar a conta e obter `user_id` a partir da sessão validada.
2. Receber `project_id` pela rota (ou contexto explícito), considerando-o entrada não confiável.
3. Consultar membership ativa e papel/grants no projeto; rejeitar antes de expor dados.
4. Abrir transação e setar `app.user_id` e `app.project_id` usando `set_config(..., true)` (transaction-local), nunca configuração persistente na conexão.
5. Aplicar política de autorização da ação/recurso.
6. Executar repositories sempre com `project_id`; usar FKs compostas para validar relações internas.
7. Encerrar/rollback/commit e remover contexto da transação. Testar reuse da conexão pooled para outro projeto.

A lista abaixo descreve uma policy candidata e só se aplica se a ADR de isolamento aprovar RLS; não constitui requisito de produto nem decisão técnica já tomada. Para tabelas `project_id`-scoped:

- `USING (project_id = nullif(current_setting('app.project_id', true), '')::uuid)`.
- `WITH CHECK` com a mesma condição.
- Contexto ausente/malformado resulta em zero linhas ou erro seguro, nunca acesso global.
- `ENABLE ROW LEVEL SECURITY` e `FORCE ROW LEVEL SECURITY`.
- Role runtime não é owner da tabela e não tem `BYPASSRLS`.
- Role de migration é separada. A role worker recebe apenas capabilities necessárias; cada job leva `project_id` e cria sua própria transação/contexto.
- Não manter policy worker `USING (true)` em tabelas de negócio; exceções de fila/outbox devem ser delimitadas por função/colunas/job e testadas.

`GET /me/projects` precisa descobrir projetos sem contexto de projeto ativo. Usar policy específica para o usuário ver somente suas próprias memberships ativas e metadados de seus projetos; não fazer consulta sem filtro global.

### 12.3 Outros canais de vazamento

- Cache: chavear por `project_id` e, quando aplicável, `user_id`/permissão; invalidar na remoção de membership/alteração de grants. Nunca reutilizar cache sem escopo.
- Storage: prefixo/chave associado ao project id; autorização no backend antes de gerar URL assinada; URL curta; arquivo em quarentena não pode ser baixado.
- Background jobs: incluir project id explícito, validar estado e membership/autoridade do ator original quando relevante; idempotência e auditoria.
- Logs/metrics: não incluir conteúdo privado, tokens ou corpo de mensagens; evitar labels com IDs pessoais de alta cardinalidade.
- Export: sempre limitado ao projeto e autorizado; admin global não pode exportar conteúdo privado automaticamente.

## 13. Plano de migrations e migração de dados

### 13.1 Situação atual observada

A API usa PostgreSQL, SQLAlchemy 2 e Alembic. O histórico local contém:

- `0001_phase1_initial.py` — cria schema e policies da baseline Organization/tenant.
- `0002_evidence_scanning_retention.py` — adiciona recursos de evidência/retention.

O modelo atual usa `Organization`, `OrganizationMembership`, `RoleBinding` e `TenantMixin.tenant_id` referenciando `vw_organizations`. `Project` atual é dependente de `Community`; `Team` também está associado à Community; não há titularidade `ownership_holder_id`, nem flags `require_master`/`require_po` no modelo atual.

### 13.2 Risco de reprodutibilidade do histórico

A migration `0001_phase1_initial.py` usa `Base.metadata.create_all()` e importa o `model_registry` ativo. Isso acopla o resultado de uma revision histórica aos models atuais. Se os models forem substituídos antes de estabilizar o snapshot, uma instalação nova pode executar `0001` com estrutura diferente daquela que foi aplicada em bancos existentes.

**Gate obrigatório antes de trocar os models:** congelar a definição da baseline antiga usada por `0001` (snapshot/metadata legado versionado dentro de `migrations/`, ou DDL equivalente controlado pela própria migration) e criar teste de equivalência de schema. Preservar revision IDs, relação `down_revision` e semântica aplicada em bancos existentes. Qualquer correção no código-fonte da migration histórica deve ser explicitamente documentada e demonstrar equivalência; não reescrever commits nem migration history.

### 13.3 Estratégia recomendada

1. **Inventário e backup:** exportar schema e dados existentes antes de qualquer migration não local; conferir migrations aplicadas e head em cada ambiente.
2. **Congelar baseline histórica:** isolar metadata/DDL Organization legado para que `0001` e `0002` continuem reproduzíveis.
3. **Nova revision sequencial:** criar `0003` (nome final a definir) com operações Alembic explícitas, não `create_all()` dinâmico; introduzir as tabelas Project-first e constraints.
4. **Colisão de tabelas:** tabelas atuais `vw_projects`, `vw_communities` e `vw_teams` possuem semântica tenant/community antiga. Fazer rename controlado para esquema/tabelas `legacy` antes de criar as novas definições com nomes finais; migrar FKs/policies com revisão explícita. Não fazer overwrite silencioso.
5. **Dados locais descartáveis:** como o mantenedor autorizou reset dos volumes locais específicos, um ambiente de desenvolvimento poderá ser recriado do zero após confirmar projeto/volume e que nenhum outro sistema o utiliza. Isso não autoriza purga de produção, de dados remotos ou de histórico Git.
6. **Dados não descartáveis/produção:** não mapear Organization→Project automaticamente. Uma Organization pode conter comunidades/projetos em cardinalidades diferentes da V1.2; requer tabela de correspondência e aprovação do dono dos dados. Preservar legado em staging/backup até reconciliação formal.
7. **Dual-run não presumido:** não fazer leitura/escrita simultânea em tabelas antigas e novas sem regra de consistência, idempotência e reconciliação. Preferir corte controlado por milestone.
8. **Isolamento no banco:** definir a estratégia por ADR. Se RLS for aprovada, criar/validar policies para cada tabela project-scoped na mesma revision de criação; se não for adotada, demonstrar e testar a alternativa de isolamento no banco. Uma tabela de projeto sem mecanismo de isolamento equivalente é blocker de segurança.
9. **Seed:** criar seed separado e somente em `VULPES_ENV=development` ou comando explicitamente de dev, usando contas/projetos/dados sintéticos. Nunca semear usuários/credenciais reais em produção.
10. **Validação:** migration fresh install, upgrade a partir do head 0002, downgrade onde seguro, schema diff, constraints, estratégia de isolamento aprovada (incluindo testes RLS em PostgreSQL real somente se RLS for adotada) e testes de rollback.

### 13.4 Ordem lógica de criação

1. `UserAccount`/identidade global (preservar ou expandir a tabela de usuário com migration explícita).
2. Identidades externas, sessões, verificação e reset.
3. `Project` e ciclo de vida.
4. `Community` com FK `project_id UNIQUE NOT NULL`.
5. `ProjectMembership` e índices parciais de papéis.
6. `ProjectInvitation` e grants Guest.
7. `Team` e `TeamMembership` com FKs compostas.
8. Ownership transfer e estados de governança.
9. Integrações/bindings Jira e GitHub.
10. Auditoria, preferências, outbox e índices operacionais.
11. Policies RLS e grants a roles runtime/worker, caso a ADR aprove RLS; em qualquer estratégia, executar testes de isolamento.

### 13.5 Constraints e índices

Além dos itens em 3.3:

- FK `projects.created_by → user_accounts.id` e `projects.ownership_holder_id → user_accounts.id`.
- FK `communities.project_id → projects.id` unique.
- FK `(project_id, user_id)` em memberships com unique.
- FKs compostas `(project_id, team_id)` e `(project_id, project_membership_id)` para TeamMembership.
- FK `(project_id, project_membership_id)` para grants Guest.
- Indexes em `project_id`, estados, `expires_at`, `revoked_at`, `accepted_at` e chaves externas consultadas.
- Partial unique index em Master/PO ativos; concorrência reforçada por lock da linha Project.
- Checks para statuses e roles; nunca confiar só em enum no Python.

### 13.6 Reset do banco local

Operação local deverá:

1. Confirmar Compose project e nomes reais dos volumes.
2. Listar volumes `vulpes_work_db`, `vulpes_work_uploads`, `clamav_db`, `vulpes_work_backups` e verificar labels/uso.
3. Confirmar que nenhum volume é compartilhado com app externo.
4. Remover somente esses volumes pertencentes ao projeto Vulpeswork, após revisão do mantenedor; não usar `docker system prune`.
5. Subir serviços e executar migrations a partir de banco vazio; executar seed dev separado.

A Pré-Fase 1 não removeu volumes neste ambiente: o ZIP não contém dados de volumes Docker e o runtime não fornece acesso comprovado ao daemon Docker do mantenedor.

## 14. Contratos HTTP esperados

As rotas abaixo são **contratos propostos**, não rotas implementadas nem nomenclatura final aprovada. Usar prefixo versionado `/api/v1`. IDs são UUIDs; respostas não retornam hashes de token, segredos nem dados privados desnecessários.

### 14.1 Autenticação (M1)

| Método/rota | Finalidade | Proteções/efeitos |
|---|---|---|
| `POST /auth/register` | Criar conta | Rate limit, anti-enumeração, enviar verificação |
| `POST /auth/login` | Criar sessão | Comparar credencial, cookie seguro, rate limit |
| `POST /auth/logout` | Revogar sessão atual | CSRF se cookie; idempotente |
| `POST /auth/logout-all` | Revogar sessões da conta | Reautenticação recomendada |
| `GET /auth/session` | Estado resumido da sessão | Sem retornar token |
| `POST /auth/email/verify` | Consumir token de verificação | Único e expiração configurada |
| `POST /auth/email/resend` | Reenviar verificação | Rate limit, resposta neutra |
| `POST /auth/password/forgot` | Solicitar recuperação | Anti-enumeração, rate limit |
| `POST /auth/password/reset` | Consumir reset | Token único, revogar sessões |
| `GET /auth/google/start` | Iniciar OIDC | state, nonce, PKCE |
| `GET /auth/google/callback` | Validar OIDC | issuer/audience/nonce/state; associação explícita |

### 14.2 Projetos e comunidade (M2)

| Método/rota | Finalidade | Proteções/efeitos |
|---|---|---|
| `GET /me/projects` | Listar projetos em que usuário tem membership | Somente memberships próprias ativas ou metadados permitidos |
| `POST /projects` | Criar projeto | Conta verificada; transação Project+Community+membership(s)+audit |
| `GET /projects/{project_id}` | Detalhe contextual | Membership ativa; estado e flags sem campos secretos |
| `PATCH /projects/{project_id}` | Atualizar campos permitidos | Role/autoridade específica; validar estado |
| `GET /projects/{project_id}/community` | Obter Comunidade 1:1 | Membership e escopo do mesmo Project |

### 14.3 Membership, papéis e convites (M3)

| Método/rota | Finalidade | Proteções/efeitos |
|---|---|---|
| `GET /projects/{project_id}/members` | Listar memberships | Master ou visibilidade explicitamente permitida |
| `POST /projects/{project_id}/invites` | Criar convite | Master; 7 dias; token raw só em envio inicial |
| `POST /invites/{token}/accept` | Aceitar convite | Conta/e-mail verificado; uso único; transaction lock |
| `POST /projects/{project_id}/invites/{id}/revoke` | Revogar | Master; audit |
| `POST /projects/{project_id}/invites/{id}/resend` | Reenviar | Master; invalidar anterior, novo token e rate limit |
| `PATCH /projects/{project_id}/members/{membership_id}` | Alterar role/grants/status | Master; validar invariantes e concurrency |
| `GET/PATCH /projects/{project_id}/members/{membership_id}/guest-grants` | Ler/alterar grants Guest | Master; allowlist; audit |

### 14.4 Governança e lifecycle (M4/M6)

| Método/rota | Finalidade | Proteções/efeitos |
|---|---|---|
| `POST /projects/{id}/ownership-transfers` | Iniciar oferta de titularidade | Titular atual; destino membro ativo; audit |
| `POST /ownership-transfers/{id}/accept` | Aceitar transferência | Destinatário autenticado; confirmação explícita; lock/atomicidade |
| `POST /projects/{id}/master-transfers` | Iniciar transferência de Master | Master atual; candidato elegível; aceite |
| `POST /projects/{id}/master-recovery` | Iniciar recuperação excepcional | Titular; step-up verification; parâmetros do D-08 fechados antes de habilitar |
| `POST /projects/{id}/archive` | Arquivar | Titular atual; idempotente/audit |
| `POST /projects/{id}/soft-delete` | Exclusão lógica | Titular atual; confirmação forte; sem purge |
| `POST /projects/{id}/restore` | Restaurar | Titular atual; revalidar condições/audit |

### 14.5 Times (M5)

| Método/rota | Finalidade | Proteções/efeitos |
|---|---|---|
| `GET /projects/{id}/teams` | Listar times | Membership e visibilidade permitida |
| `POST /projects/{id}/teams` | Criar time | Master; unique por projeto |
| `PATCH /projects/{id}/teams/{team_id}` | Editar/desativar time | Master; validar mesmo project_id |
| `POST /projects/{id}/teams/{team_id}/members` | Adicionar membro | Master; membership ativa e papel elegível |
| `DELETE /projects/{id}/teams/{team_id}/members/{membership_id}` | Remover membro do time | Master; idempotente/audit |

### 14.6 Contexto do frontend (M8)

| Método/rota | Finalidade | Proteções/efeitos |
|---|---|---|
| `GET /me/projects` | Projetos selecionáveis | Sem vazamento entre memberships |
| `GET /projects/{id}/context` | Papéis, grants, estado e capacidades do usuário no projeto | Revalidar membership; só retornar capabilities derivadas e seguras |

Não criar endpoint genérico de administração global para ler qualquer dado de projeto. Não confiar em `X-Organization-ID`; o contexto futuro deve ser Project-first e verificado no backend.

## 15. Frontend e troca de projeto

- Após autenticação, buscar `GET /me/projects`.
- Se zero projetos, exibir estado de onboarding/criação; não inventar membership.
- Se um ou mais projetos, exibir seletor com projetos em que a conta tem acesso.
- Contexto ativo deve ser parte da rota/estado de navegação; backend valida todo request.
- Ao trocar projeto, cancelar requisições em andamento, limpar/segregar cache, resetar queries e atualizar breadcrumbs/permissions.
- Se acesso foi revogado, limpar conteúdo imediatamente e redirecionar para a lista de projetos com mensagem genérica.
- Estados distintos: draft; active; archived; soft-deleted; `governance_limited`; PO obrigatório ausente; integração Jira ausente.
- Botões/menus podem ser ocultados por capability recebida, mas API responde `403` mesmo se o cliente adulterar a UI.
- Não armazenar tokens OIDC nem segredo de sessão em `localStorage`.

## 16. Testes de aceite e quality gates

### 16.1 Banco e migrations

- Fresh install desde base vazia e upgrade desde `0002`.
- Testar downgrade somente onde reversível e documentado.
- Verificar constraints, indexes, FKs compostas e a estratégia de isolamento aprovada no PostgreSQL real; validar políticas RLS somente se a ADR adotar RLS.
- Testar duas transações concorrentes disputando último Master/PO, transferência e aceite de convite.
- Testar que falha/rollback não deixa Project sem Community ou transferências parciais.
- Comparar schema criado com migrations contra metadata esperada sem gerar DDL silencioso.

### 16.2 API e autorização

- Testar todos os endpoints com usuário autorizado e não autorizado.
- Trocar UUIDs de project, membership, team, invite, binding e arquivo (IDOR).
- Membership removida deve perder acesso no request seguinte.
- Guest sem grant não lê recurso; grant em Projeto A não vale no B.
- Titular não membro não lê conteúdo; pode somente executar poderes mínimos documentados.
- Admin global não lê conteúdo privado.
- Revogação de convite/token e replay falham.
- PO faltante bloqueia somente operações dependentes do PO, mantendo operação previamente autorizada.
- Ausência Master opcional não produz alerta de governança limitada.

### 16.3 Testes de isolamento

- Sem contexto de projeto, o mecanismo de isolamento aprovado nega consulta/mutação; se RLS for adotada, provar especificamente a negação sem `app.project_id`.
- Project A e B usando mesma conexão pooled: após commit/rollback A, request B não herda A.
- Inserção com foreign keys entre projects falha.
- Worker sem project context não lê tabelas de negócio; job com A não acessa B.
- Cache, anexos e exportações segregados.

### 16.4 Identidade

- E-mail não verificado não pode aceitar convite ou criar membership protegida.
- Token expired, revoked, replay ou alterado falha genericamente.
- OIDC com state/nonce/issuer/audience inválidos falha; associação de conta exige controle demonstrado.
- Reset de senha revoga sessões conforme política.
- Login/registro/forgot têm rate limit e resposta anti-enumeração.

### 16.5 Frontend

- Usuário vê somente seus projetos.
- Troca de projeto limpa cache e contexto antigo.
- Revogação e resposta 403 removem dados privados renderizados.
- UI não habilita capacidades negadas pelo contexto; manipulação manual não passa pelo backend.

## 17. Critérios de saída da Fase 1

- Invariantes de identidade, projeto, comunidade, memberships, papéis, transferências e lifecycle estão cobertas por testes no PostgreSQL.
- Nenhuma rota de negócio depende de Organization como fronteira final de autorização.
- Isolamento provado para API, banco, cache, anexos e jobs.
- Guest é deny-by-default.
- Admin global não tem bypass de conteúdo.
- RLS (se ADR aprovar) opera em runtime e foi testado com roles reais não-owner.
- Migrações fresh/upgrade executam do mesmo histórico de modo reproduzível.
- Oito milestones concluídos com evidência, builds e CI verdes.
- Documentação e decisões permanecem coerentes.

## 18. Gates técnicos por milestone

A Fase 1 está autorizada desde 17/12/2026. Os gates abaixo bloqueiam somente o milestone ou a fatia funcional correspondente; decisões de M2–M8 não devem ser antecipadas como pré-condição global de M1. AUTH-01 e AUTH-02 foram aprovadas em 17/12/2026 e devem ser implementadas conforme seus parâmetros. O CI completo é checkpoint de encerramento da Fase 1, não gate de avanço entre milestones, conforme orientação do mantenedor.

### Antes de M1 — Identidade e autenticação

- ADR de sessão e contrato de armazenamento/validação/revogação.
- Parâmetros de expiração de sessão e de reset de senha.
- Rate limiting, critérios de bloqueio e proteção contra enumeração/abuso.
- Contrato Google OIDC e linking seguro de identidade local/Google, incluindo prova de controle (AUTH-02).
- Parâmetros de autenticação e expiração correspondentes (AUTH-01).
- Estratégia de envio/inspeção de e-mail para desenvolvimento e testes, sem confundi-la com a escolha do provedor de produção de D-10.
- Congelamento da baseline histórica Alembic (`0001`/`0002`) e teste de equivalência antes de alterar models ou migrations funcionais.

### Antes de M2 — Projetos, titularidade inicial e Comunidade 1:1

- Estratégia física de migração `Organization` → `Project`.
- ADR de isolamento por projeto e estratégia de banco; RLS somente se aprovada na ADR.
- Estados de Project e regras/transições de criação e ativação.
- Fechamento de G-M2-01 e G-M2-02, descritos na seção 19.

### Antes de M3 — Memberships, papéis e convites

- Matriz implementável de grants Guest, preservando os limites de produto já aprovados.
- Contratos de convite, aceite, expiração, revogação e reenvio.

### Antes de M4 — Transferências e governança

- Parâmetros D-08 de inatividade, espera e verificação reforçada para recuperação excepcional de Master.
- Transições de governança e tratamento de PO ausente, sem confundir ausência de PO com `governance_limited`.

### Antes de M6 — Ciclo de vida do projeto

- Estados de ciclo de vida e transições de arquivamento/exclusão lógica/restauração.
- Política operacional de restauração, retenção e salvaguardas contra purga indevida.

### Antes de M7/M8 — Segurança, isolamento e troca de contexto

- Testes completos de isolamento na estratégia aprovada (RLS incluída somente se adotada), cobrindo API, banco, cache, arquivos e workers.
- Auditoria de operações críticas, revogação e contexto de projeto.
- Troca segura de contexto no frontend, com limpeza/segregação de cache e tratamento de requisições concorrentes.

D-08 não bloqueia M1; D-10 (provedor SMTP, limites de anexos e quotas) deve estar fechado antes do uso correspondente em produção, não como condição para preparar M1. A aprovação de um milestone não aprova automaticamente os seguintes.

## 19. Ambiguidades de domínio a resolver antes de M2

### G-M2-01 — Criador com `require_master=false` e `require_po=false`

As duas flags são independentes e ambas podem estar desativadas. Nesse cenário, o criador continua sendo o titular inicial, mas não há Master ou PO obrigatório. As regras aprovadas ainda não definem qual vínculo inicial o criador recebe nem como poderá administrar convites e times sem uma membership/papel indevidamente concedido. O projeto pode ficar sem uma pessoa com capacidade administrativa operacional, embora exista um titular para ações de ciclo de vida.

Alternativas a avaliar, sem decisão automática:

1. **Titular sem membership, com capacidades de ciclo de vida explicitamente limitadas.** Preserva a separação titularidade/papel, mas não resolve por si só a administração de convites e times; exige definir como o projeto sai dessa condição.
2. **Vínculo técnico de titularidade sem papel de projeto**, com apenas as capacidades mínimas aprovadas para bootstrap/gestão inicial, sem equivaler a Master, PO, Dev ou Guest. É a direção técnica recomendada para avaliação, pois preserva as flags independentes e evita atribuição silenciosa de um papel existente; requer decisão explícita sobre capacidades e modelo.
3. **Exigir pelo menos uma das flags ativa na criação.** Simplifica bootstrap, mas restringe o conjunto de combinações permitido pelas flags independentes e, portanto, exigiria alteração explícita da regra de produto.

**Recomendação técnica, não decisão:** aprofundar a alternativa 2, com permissões mínimas e explícitas, e levar a semântica ao mantenedor para aprovação antes de M2. Não criar novo papel, membership ou permissão sem essa aprovação.

### G-M2-02 — Descoberta de projetos pelo titular sem membership

A matriz permite ao titular sem membership executar ações específicas de ciclo de vida, mas não concede leitura do conteúdo privado. A especificação deve definir como esse titular localiza o projeto que pode arquivar, excluir logicamente ou restaurar.

**Alternativa técnica recomendada para avaliação:** endpoint/visão de titularidade, por exemplo `GET /me/owned-projects`, limitado a metadados estritamente necessários para localizar e operar o projeto (identificador, nome e estado de ciclo de vida). A autorização de cada ação continua verificando `ownership_holder_id` no backend. A resposta não deve incluir descrição, documentos, tickets, membros, mensagens, integrações, contagens ou qualquer conteúdo privado além do mínimo que o mantenedor aprovar.

Esta proposta não concede membership nem leitura de conteúdo privado. O contrato e os metadados exatos devem ser aprovados antes de M2; a dependência deve ser revalidada antes do fluxo de lifecycle correspondente em M6.
