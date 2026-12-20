# Registro de decisões de produto — Vulpeswork V1.2

- **Versão:** 1.2 — consolidação complementar de 08/12/2026
- **Fonte normativa:** `docs/DOCUMENTO_GERAL.md` e decisões explícitas do mantenedor
- **Objetivo:** registrar o que está aprovado, o que é recomendação técnica e o que permanece como gate.

**Aprovado** significa decisão explícita do mantenedor. **Proposto** é recomendação técnica não aprovada como requisito de produto. **Pendente** é decisão/parâmetro que ainda exige fechamento. **Substituído** identifica entendimento anterior que deixou de prevalecer.

**Estado em 17/12/2026:** a Fase 1 está autorizada e M1 — Identidade e autenticação — está em execução. M1.0 foi validado localmente pelo mantenedor; M1.1 foi implementado na cópia de trabalho e aguarda validação PostgreSQL específica. AUTH-01 e AUTH-02 foram fechadas pelo mantenedor em 17/12/2026. O CI completo é checkpoint de encerramento da Fase 1, não gate entre milestones. D-08 continua como gate de M4, e D-10 deve estar fechado antes da operação correspondente em produção. A autorização da Fase 1 não aprova automaticamente propostas técnicas como RLS.

## 1. Decisões aprovadas do domínio e produto

| ID | Decisão | Estado | Consequência principal |
|---|---|---|---|
| DEC-001 | Conta é global e pode participar de vários projetos privados | Aprovado | Membership e papel existem no escopo do projeto |
| DEC-002 | Projeto é a fronteira central de dados, autorização, membros, times, integrações e comunicação | Aprovado | Sem Organização empresarial obrigatória ou acesso implícito entre projetos |
| DEC-003 | Cadastro aberto; qualquer conta cadastrada pode criar projetos | Aprovado | Criação de projeto e titularidade são fluxos de primeira classe |
| DEC-004 | Papéis de projeto: Master, PO, Dev e Guest; uma pessoa tem um papel por projeto | Aprovado | Papel não é global; Guest usa grants próprios |
| DEC-005 | `require_master` e `require_po` são independentes | Aprovado | As exigências não são inferidas uma da outra |
| DEC-006 | No máximo um Master; ausência permitida quando `require_master=false` | Aprovado | Ações Master ficam indisponíveis quando o papel opcional está ausente |
| DEC-007 | Se `require_master=true` e não há Master, projeto entra em `governance_limited` | Aprovado | Projeto permanece acessível conforme permissões; operações exclusivas de Master bloqueadas e alerta gerado |
| DEC-008 | `require_po=true` exige exatamente um PO ativo; se existe Master ativo, devem ser pessoas diferentes; sem Master ativo porque `require_master=false`, o criador pode ser PO único e membro único | Aprovado | Master e PO nunca se acumulam; o PO único não é convertido em Dev |
| DEC-009 | Criador original, titular atual e Master são conceitos distintos | Aprovado | `created_by`, `ownership_holder_id` e role Master são independentes |
| DEC-010 | Criador é titular inicial; titularidade transfere-se por processo separado de Master | Aprovado | Transferência deve ocorrer antes da saída do titular atual |
| DEC-011 | Titular controla arquivamento, exclusão lógica e restauração, sem acesso geral/Master automático | Aprovado | Poder de titularidade é mínimo e não implica membership |
| DEC-012 | Titular pode designar Master quando Master obrigatório está ausente | Aprovado | Designação validada e auditada; sem acesso automático ao conteúdo |
| DEC-013 | Comunidade é criada automaticamente e tem relação 1:1 com Projeto | Aprovado | Não representa empresa nem agrupa projetos |
| DEC-014 | Uma pessoa membro pode pertencer a vários times do mesmo projeto; time pertence diretamente a um projeto | Aprovado | Membership de time N:M dentro do projeto |
| DEC-015 | Atribuição futura pode ser a time, Dev ou ambos; se ambos, Dev pertence ao time | Aprovado | Fila de time e responsável individual coexistem; fluxo de tickets é Fase 2 |
| DEC-016 | Não existe papel de líder de time | Aprovado | Master administra estrutura e composição |
| DEC-017 | Master administra membros, convites, papéis e times | Aprovado | PO não administra membership/time |
| DEC-018 | Master e PO não executam nem revisam tarefas de desenvolvimento no modo normal; Master aprova ao final | Aprovado | Revisão técnica é feita por Dev diferente do autor |
| DEC-019 | Dev pode revisar trabalho de outro time quando designado, nunca o próprio | Aprovado | Elegibilidade depende de autoria, papel e projeto |
| DEC-020 | Modo Solo é política operacional, não papel; revisão independente pode ser dispensada por exceção auditada | Aprovado | Não criar peer review fictício; segundo membro encerra o modo |
| DEC-021 | Administração global é separada de Master e não recebe acesso automático ao conteúdo de projetos | Aprovado | Suporte/admin global não é bypass de autorização |
| DEC-022 | Um projeto Vulpeswork liga-se a exatamente um projeto Jira; Jira Project liga-se a no máximo um Vulpeswork | Aprovado | Cada projeto conectado tem binding 1:1 exclusivo |
| DEC-023 | Jira Cloud primeiro; Jira Data Center fica para fase futura | Aprovado | Não antecipar compatibilidade |
| DEC-024 | Jira é fonte oficial dos campos nativos de tickets; Vulpeswork mantém workflow interno | Aprovado | Sincronização e conflitos explícitos |
| DEC-025 | Um projeto Vulpeswork pode ter vários repositórios GitHub | Aprovado | Cada repositório tem identidade, permissões e estado próprios |
| DEC-026 | GitHub App será avaliada como mecanismo principal de autorização | Aprovado como direção | Escopos e implementação detalhada ainda não aprovados |
| DEC-027 | Operações de escrita no GitHub exigem autorização explícita e auditoria | Aprovado | Sugestão de texto e escrita são capacidades separadas |
| DEC-028 | Comunicação inicial é escrita; sem chamadas de voz/vídeo, reuniões ou compartilhamento de tela | Aprovado | Não replicar integralmente Teams/WhatsApp/Discord na primeira versão |
| DEC-029 | Comunidade tem Geral, Avisos, canais de time e canais privados explicitamente concedidos | Aprovado | Só Master cria canais/supervisiona; Avisos: leitura geral e publicação Master |
| DEC-030 | Master/admin global não têm acesso automático a mensagens privadas | Aprovado | Privacidade separada da supervisão de canais |
| DEC-031 | Autor pode editar a própria mensagem com indicador; exclusão deixa auditoria | Aprovado | Política de retenção/exportação continua própria |
| DEC-032 | Mensagens privadas globais 1:1 são futuras; grupos privados ficam para futuro distante | Aprovado | Fora da Fase 1 e da primeira versão de comunicação |
| DEC-033 | Homepage usa lua complementar e atalhos personalizáveis sem limite fixo de quatro | Aprovado | Atalhos só apontam para áreas autorizadas |
| DEC-034 | PO pode ver alertas e configurar regras de alerta | Aprovado | Alertas não são somente leitura para PO |
| DEC-035 | Dashboards têm preferências pessoais; templates compartilhados não compartilham preferências automaticamente | Aprovado | Widgets têm fonte, filtros, período, config e posição |
| DEC-036 | Analytics legado em Streamlit permanece durante migração gradual para React | Aprovado | Preservar lógica útil e migrar progressivamente |
| DEC-037 | Arquivos usam armazenamento de objetos, validação/antimalware e URLs temporárias | Aprovado | Binários não ficam em PostgreSQL como padrão |
| DEC-038 | Tema escuro padrão, raposa orgânica principal, lua complementar e efeitos discretos | Aprovado | Paleta `#09171F`, `#CEA17A`, `#3E4E5A` |
| DEC-039 | Criação com `require_po=true`: se criador assume Master e falta PO distinto, Project e Community persistem em draft até convite aceito e atribuição de PO, ou `require_po` desativado antes da ativação; se não houver Master ativo porque `require_master=false`, criador pode ser PO único e membro único | Aprovado | Resolveu D-04; mantém papel PO no Modo Solo |

## 2. Decisões complementares aprovadas em 08/12/2026

| ID | Decisão consolidada | Estado | Consequência técnica |
|---|---|---|---|
| D-01 / D-02 | Transferência de titularidade exige que o destinatário já seja membro ativo do projeto e aceite formalmente | **Aprovado** | Oferta e aceite explícitos; concluir atomicamente; não transferir unilateralmente |
| D-03 | Se projeto exigir PO e ficar sem PO, registrar estado específico de ausência de PO; trabalho já autorizado pode continuar e operações que dependem de decisão do PO ficam bloqueadas | **Aprovado** | Não reutilizar automaticamente `governance_limited`, que representa ausência de Master obrigatório |
| D-05 | Modo Solo não concede permissões adicionais; a pessoa mantém as permissões do papel formal | **Aprovado** | Não converter PO em Dev nem conceder criação/aprovação fora do role; dispensa de revisão é exceção auditada, não grant geral |
| D-06 | Guest tem permissões individuais e negadas por padrão: informações gerais conforme autorização; documentação/tickets em leitura conforme autorização; anexos/comentários somente com autorização; mensagens somente em canais autorizados; execução negada por padrão; administração, times/memberships e auditoria completa negadas | **Aprovado** | Implementar allowlist por recurso/ação; ausência de grant é deny |
| D-07 | Fase 1 contempla arquivamento, exclusão lógica e restauração; não haverá purga automática | **Aprovado** | Exclusão definitiva, retenção completa e exportação exigem política própria posterior |
| D-08 | Recuperação excepcional de Master é separada da transferência normal; titularidade atual conduz o processo sob regras de governança; requer verificação reforçada e auditoria; admin global não ganha acesso privado automaticamente | **Política aprovada; parâmetros pendentes** | Tempos de inatividade/espera e parâmetros de verificação devem ser propostos e fechados antes de implementar o fluxo |
| D-15 | PO: zero ou um quando `require_po=false`; exatamente um quando `require_po=true` e governança válida | **Aprovado** | Não permitir múltiplos POs ativos |
| D-16 | Convites de sete dias, tokens de uso único, revogação, reenvio com novo token, rate limiting; membership somente após aceite válido; verificação de e-mail; recuperação de conta; login e-mail/senha e Google | **Aprovado** | Hash-only de tokens, anti-replay e fluxos completos de auth/onboarding |
| D-17 | Projeto pode ser criado e ativado sem Jira; gerenciamento de tickets só habilita após associação válida com Jira | **Aprovado** | Jira opcional para criação/ativação; feature ticket management condicionada ao binding |

## 3. Recomendações técnicas (não são decisões de produto)

| ID | Proposta | Estado | Justificativa/impacto |
|---|---|---|---|
| PROP-001 | Isolamento híbrido: autorização na aplicação + PostgreSQL RLS + FKs compostas | Recomendado para ADR | Reduz risco de query sem filtro; requer contexto transacional e testes PostgreSQL |
| PROP-002 | Sessões opacas server-side em cookie HttpOnly/Secure/SameSite com token hash-only no banco | Recomendado para ADR | Evita tokens de longa duração em localStorage; requer CSRF |
| PROP-003 | Senha com Argon2id e tokens de sessão/convite/reset de alta entropia e hash-only | Recomendado | Segurança adaptativa e prevenção de replay |
| PROP-004 | Outbox transacional para e-mail/notifications e jobs | Recomendado | Side effects confiáveis após commit e idempotência |
| PROP-005 | Object storage segregado por projeto e URLs temporárias de curta duração | Recomendado | Minimiza exposição de binários e links permanentes |
| PROP-006 | GitHub App com escopos mínimos por instalação | Recomendado | Evita credenciais amplas; avaliação detalhada permanece futura |
| PROP-007 | `SELECT ... FOR UPDATE` na linha Project para mudanças de papéis/titularidade/cardinalidade | Recomendado | Serializa operações concorrentes |
| PROP-008 | Migração com schema legado isolado e revisions novas explícitas, sem mapear Organization automaticamente para Project | Recomendado | Preserva dados e evita falso mapeamento de domínio |

## 4. Decisões e parâmetros ainda pendentes

| ID | Questão pendente | Gate | Impacto |
|---|---|---|---|
| D-08-P | Parâmetros operacionais de inatividade, janela de espera e verificação reforçada para recuperação de Master | M4, antes de expor o fluxo | Evitar takeover e abuso do processo excepcional |
| D-09 | Critério objetivo para invalidar revisão após mudança de código | Antes da Fase 2 | Validade da aprovação técnica |
| D-10 | Provedor SMTP, limites de anexos e quotas | Antes de uso em produção | Operação de e-mail e armazenamento |
| D-11 | Suporte Jira Data Center | Antes de priorizar suporte futuro | Compatibilidade de API e instalação |
| D-12 | GitHub App: escopos, eventos e autorização | Antes da Fase 5 | Segurança de repositórios |
| D-13 | Mensagens privadas 1:1: edição, exclusão, retenção e exportação | Antes da Fase 4 correspondente | Privacidade e governança |
| D-14 | Biblioteca de componentes/widgets e contratos de templates de dashboard | Antes da Fase 7 | Compatibilidade e segurança de widgets |
| AUTH-01 | Parâmetros de senha, sessão, tokens temporários, rate limit, enumeração e bloqueio | **Aprovado em 17/12/2026** | Argon2id, 12–128 caracteres; sessão idle 12 h/absoluta 7 dias; verificação 24 h/reset 30 min; login 5 falhas por conta/IP e 20 tentativas/IP em 15 min; recuperação 3/e-mail/h; reenvio 60 s e máximo 3/e-mail/h; cadastro 5/IP/h; sem bloqueio permanente; token opaco hash-only, cookie HttpOnly e CSRF |
| AUTH-02 | Contrato Google OIDC e associação explícita de conta local/Google | **Aprovado em 17/12/2026** | Authorization Code + PKCE S256, state/nonce, issuer/audience/assinatura/claims verificados por Authlib; validar email_verified; nunca vincular só por igualdade de e-mail; conta local exige sessão autenticada e reautenticação por senha |
| LIFE-01 | Prazo/janela de restauração, retenção, exportação e eventual exclusão definitiva | Antes de qualquer purga/produção | A exclusão lógica da Fase 1 não autoriza apagar dados |
| GUEST-01 | Catálogo final de sub-recursos/ações configuráveis, mantendo os limites aprovados de D-06 | M3 | Granularidade dos grants sem ampliar privilégios |
| INTEG-01 | Política para permitir ou proibir o mesmo repositório GitHub em múltiplos projetos Vulpeswork | Antes do binding GitHub | Unicidade/compartilhamento de bindings |

## 5. Registros substituídos ou não normativos

- A afirmação antiga de que todo projeto tem exatamente um Master em qualquer estado foi substituída pelas flags independentes `require_master` e `require_po`.
- A suposição de que criador, titular e Master são sempre a mesma pessoa foi substituída por responsabilidades independentes.
- A Comunidade não é agrupador de projetos; sua relação é 1:1.
- A formulação antiga de quatro atalhos fixos foi substituída por atalhos personalizáveis sem limite fixo.
- `Organization`/tenant no runtime é baseline legado, não fronteira final do domínio.
- Spike RLS, documentação arquivada e recomendações antigas são evidência/referência, não política aprovada de isolamento.
- D-01, D-02, D-03, D-05, D-06, D-07, D-15, D-16 e D-17 não devem mais aparecer como decisões de produto em aberto. D-08 mantém somente os parâmetros operacionais pendentes.

## 6. Relação com outras fontes

- Fonte normativa: [`../DOCUMENTO_GERAL.md`](../DOCUMENTO_GERAL.md).
- Domínio: [`../architecture/modelo-dominio-alvo-v1.2.md`](../architecture/modelo-dominio-alvo-v1.2.md).
- Permissões: [`../architecture/matriz-permissoes-v1.2.md`](../architecture/matriz-permissoes-v1.2.md).
- Governança: [`../architecture/fluxos-governanca-v1.2.md`](../architecture/fluxos-governanca-v1.2.md).
- Integrações: [`../architecture/integracoes-e-fronteiras-v1.2.md`](../architecture/integracoes-e-fronteiras-v1.2.md).
- Especificação técnica: [`../architecture/especificacao-tecnica-fase-1-v1.2.md`](../architecture/especificacao-tecnica-fase-1-v1.2.md).
- Threat model: [`../architecture/threat-model-fase-1-v1.2.md`](../architecture/threat-model-fase-1-v1.2.md).
- Milestones: [`../roadmap/milestones-fase-1-v1.2.md`](../roadmap/milestones-fase-1-v1.2.md).
- ADR-001 — Freeze Alembic: [`adr-001-freeze-alembic-baseline.md`](adr-001-freeze-alembic-baseline.md).
- ADR-002 — Sessão, cookie e CSRF: [`adr-002-sessao-cookie-csrf.md`](adr-002-sessao-cookie-csrf.md).
- ADR-003 — Google OIDC e linking: [`adr-003-google-oidc-linking.md`](adr-003-google-oidc-linking.md).
- ADR-004 — Rate limiting de identidade: [`adr-004-rate-limiting-identidade.md`](adr-004-rate-limiting-identidade.md).
