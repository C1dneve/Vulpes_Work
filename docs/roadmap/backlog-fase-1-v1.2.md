# Backlog da Fase 1 — Fundação e estrutura multi-projeto Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** Fase 1 autorizada em 17/12/2026; M1 está em execução e M1.0 está parcialmente validado. Este backlog organiza a execução incremental e não é autorização para implementar M1–M8 em bloco; a aceitação de cada milestone é individual. Os fluxos funcionais M1 ainda não começaram, pois dependem da liberação do gate PostgreSQL/Alembic.

## 1. Objetivo e limites

Implementar a fundação global de identidade, projetos privados, membership, governança, autorização e ciclo de vida. O projeto é a fronteira de isolamento. Não criar uma Organização empresarial obrigatória. Criador, titular e Master são conceitos distintos.

**Fora da Fase 1:** Jira funcional e workflow completo de tickets (Fase 2), homepage detalhada/cards (Fase 3), calendário/dashboards detalhados (Fases 3/7), chat completo e mensagens privadas (Fase 4/futuro), integração GitHub funcional (Fase 5), alertas avançados/automações (Fase 6), assistente (Fase 8). Contratos e fronteiras podem ser documentados, mas não implementar recursos vazios ou antecipados.

## 2. Decisões aprovadas e pendência operacional

As decisões D-01/D-02, D-03, D-05, D-06, D-07, D-15, D-16 e D-17 foram aprovadas e são requisitos deste backlog. Não devem reaparecer como gates de produto em aberto.

| Gate remanescente | Questão | Afeta diretamente |
|---|---|---|
| G-01 / D-08 | Parâmetros de inatividade, período de espera e verificação reforçada para recuperação excepcional de Master | M4; bloquear somente a exposição do fluxo excepcional. Não bloqueia M1 |
| G-02 | Detalhamento técnico dos eventos/ações que dependem de decisão do PO e dos grants por recurso de Guest | M3/M4; respeitar as políticas aprovadas, sem reabrir D-03/D-06 |
| G-M2-01 | Vínculo/capacidade inicial do criador quando `require_master=false` e `require_po=false` | Fechar antes de M2; não bloquear M1 |
| G-M2-02 | Descoberta de projeto pelo titular sem membership, sem leitura privada | Fechar antes de M2 e revalidar antes do fluxo de lifecycle em M6; não bloquear M1 |

Outros itens D-09 a D-14 permanecem associados aos recursos/fases descritos no registro de decisões. O vínculo Jira não é obrigatório para criar/ativar o projeto: ticket management depende de binding válido, conforme D-17; integração funcional completa permanece na Fase 2.

## 3. Itens do backlog

### F1-AUTH-01 — Conta global e cadastro por e-mail

**Objetivo:** permitir cadastro aberto de conta global com endereço de e-mail e senha.

**Dependências:** política D-16 aprovada (verificação de e-mail, recuperação e antiabuso); parâmetros técnicos de senha/sessão na especificação de identidade.

**Critérios de aceite:**
- Uma conta global pode existir sem pertencer a qualquer projeto.
- Cadastro não cria automaticamente membership em projeto.
- Verificação de e-mail é concluída antes de operações sensíveis conforme política aprovada.
- E-mail e credenciais seguem armazenamento seguro; senha nunca é persistida em texto puro.
- Rate limit e respostas contra enumeração de contas são definidos e testados.
- Endpoints exigem estado de conta válido.

**Testes:** cadastro válido/inválido, e-mail duplicado, verificação expirada/reutilizada, abuso/rate limit, enumeração, persistência de senha segura.

### F1-AUTH-02 — Login Google e associação segura de contas

**Objetivo:** suportar login Google e associar identidade externa a uma conta local sem vinculação indevida.

**Dependências:** F1-AUTH-01; contrato OIDC; definição de prova de controle da conta local.

**Critérios de aceite:**
- Login Google cria ou autentica conta segundo regra de identidade aprovada.
- Associação com conta existente exige prova de controle adequada; coincidência de e-mail isolada não basta.
- `issuer`/`subject` da identidade externa são tratados como identificadores com unicidade e integridade.
- Callback valida `state`, `nonce`, issuer, audience e expiração.
- Revogação/desassociação não deixa conta sem meio de acesso recuperável sem fluxo aprovado.

**Testes:** callback válido, issuer/audience inválido, replay, state/nonce, usuário sem e-mail verificado, conta preexistente, tentativa de vincular identidade de terceiro.

### F1-AUTH-03 — Sessões, logout, verificação e recuperação

**Objetivo:** definir ciclo de vida de sessão e recuperação de acesso.

**Dependências:** F1-AUTH-01/02; requisitos D-16 aprovados; provedor de e-mail e parâmetros operacionais definidos na especificação técnica.

**Critérios de aceite:**
- Login por senha/Google cria sessão com expiração definida.
- Logout invalida a sessão de servidor e tokens correlatos conforme contrato.
- Verificação de e-mail e recuperação têm token seguro, expirável, de uso controlado e sem exposição em logs.
- Recuperação exige prova de posse do canal de conta e proteção antiabuso.
- Revogação de sessões e alteração de credencial têm efeito previsível.

**Testes:** expiração, revogação, token reutilizado, token inválido, concorrência, logout repetido, recuperação rate-limited.

### F1-PROJ-01 — Projeto privado e fronteira do domínio

**Objetivo:** estabelecer projeto como unidade de isolamento, sem Organização empresarial obrigatória.

**Dependências:** F1-AUTH-01; especificação do modelo conceitual.

**Critérios de aceite:**
- Projeto é privado e acessível somente ao criador/memberships autorizadas.
- Cada projeto tem identidade e configuração independentes.
- Não há associação implícita por domínio de e-mail, organização de trabalho ou outro projeto.
- Modelo alvo não exige entidade Organização empresarial.
- O modelo preserva referências `created_by` e titular atual como conceitos diferentes.
- Jira é opcional para criação e ativação. O gerenciamento de tickets só é habilitado após binding válido 1:1 com um projeto Jira; a integração funcional completa permanece na Fase 2 (D-17).

**Testes:** projeto isolado, conta com múltiplos projetos, conta sem projetos, acesso com ID de outro projeto, tentativas de consulta cruzada.

### F1-PROJ-02 — Criador, titularidade e flags de governança

**Objetivo:** modelar `created_by`, `ownership_holder_id`, Master, `require_master` e `require_po` sem colapsar conceitos.

**Dependências:** F1-PROJ-01. D-03 se aplica somente à política para PO que fique inativo/removido/perca acesso depois da ativação; a regra de criação inicial descrita abaixo está aprovada em DEC-039.

**Critérios de aceite:**
- Criador original é imutável.
- Criador é titular inicial. Quando `require_master=true`, assume Master por padrão; quando `require_master=false`, a ausência de Master é permitida.
- `require_master` e `require_po` podem ser configuradas independentemente.
- Há no máximo um Master ativo; se obrigatório e ausente após ativação, aplica-se `governance_limited`.
- `require_po=true` exige exatamente um PO ativo; se houver Master ativo, o PO deve ser outra pessoa.
- Se `require_master=false` e não houver Master ativo, o criador pode assumir PO como único papel e ser o único membro. Se as demais condições estiverem satisfeitas, o projeto pode ser ativado sem convidar uma segunda pessoa apenas para preencher PO.
- Se o criador assumir Master e não houver PO distinto, persistir Projeto e Comunidade 1:1 em rascunho. A ativação aguarda convite aceito e atribuição efetiva do papel PO, ou a desativação de `require_po` antes da ativação seguida de revalidação das demais condições.
- A Comunidade é criada com o Projeto também no estado de rascunho; o rascunho não opera como projeto ativo.
- Uma pessoa não acumula papéis no mesmo projeto; ausência de Master opcional não é falha de governança.

**Testes:** flags combinadas; `require_master=true` com criador Master e PO ainda ausente; convite recusado/aceito e atribuição efetiva; desativação de `require_po` antes da ativação; cenário `require_master=false` sem Master com criador PO único; tentativa Master=PO; Comunidade 1:1 criada no rascunho; ausência Master opcional/obrigatório e transições de status.

### F1-PROJ-03 — Criação atômica de Projeto e Comunidade 1:1

**Objetivo:** criar Comunidade automaticamente e preservar semântica 1:1.

**Dependências:** F1-PROJ-01/02.

**Critérios de aceite:**
- Criação do projeto também cria exatamente uma Comunidade, inclusive quando o projeto é persistido em rascunho por falta de PO distinto.
- A Comunidade no rascunho respeita o estado/permissões do Projeto e não tem acesso público implícito.
- Repetição/retry não produz comunidade duplicada.
- Falha no processo não deixa projeto sem Comunidade nem comunidade órfã.
- Comunidade não pode ser associada a múltiplos projetos.
- Ciclo de vida da Comunidade acompanha projeto.

**Testes:** sucesso, falha/rollback, repetição concorrente, unicidade 1:1, exclusão/restauração conforme política.

### F1-MEM-01 — Membership por projeto

**Objetivo:** administrar associação privada de uma conta a um projeto.

**Dependências:** F1-AUTH-01; F1-PROJ-01.

**Critérios de aceite:**
- Uma conta pode ter memberships em vários projetos.
- Membership de um projeto não concede acesso a outro.
- Status ativo é exigido para acesso normal.
- Remoção/suspensão revoga acesso a dados e recursos vinculados sem remover a conta global.
- Papel pertence à membership/projeto e não globalmente.

**Testes:** membership ativa/inativa, remoção, suspensão, múltiplos projetos e tentativas cross-project.

### F1-MEM-02 — Papéis Master, PO, Dev e cardinalidade

**Objetivo:** aplicar papéis e invariantes aprovados.

**Dependências:** F1-PROJ-02; cardinalidade aprovada em D-15.

**Critérios de aceite:**
- Apenas Master, PO, Dev e Guest são papéis de projeto.
- Uma conta possui um único papel por projeto.
- Há no máximo um Master ativo.
- `require_master=true` exige Master; `false` permite ausência.
- `require_po=true` exige exatamente um PO ativo; se houver Master ativo, PO deve ser outra pessoa.
- Se não houver Master ativo porque `require_master=false`, o criador pode ser o PO único e membro único.
- Papel não é atribuído globalmente.
- Só Master administra atribuição de papéis depois da configuração inicial.
- Trocas são transacionais/auditadas e preservam obrigatoriedades ou entram em política excepcional aprovada.

**Testes:** matrix role/action, cardinalidade, troca concorrente, papel incompatível, perda de papel obrigatório.

### F1-MEM-03 — Convites e permissões de Guest

**Objetivo:** permitir que Master convide pessoas para projeto privado e atribua Guest com grants limitados.

**Dependências:** F1-MEM-01/02; políticas Guest D-06 e convite/autenticação D-16 aprovadas.

**Critérios de aceite:**
- Convite tem escopo de projeto, destinatário/conta, papel proposto, status e validade conforme política aprovada.
- Somente Master administra convites após criação; criador pode configurar grants iniciais.
- Convite é vinculado à conta correta e não pode ser aceito por terceiro.
- Quando um convite de papel PO é usado para completar um projeto em rascunho, a ativação só ocorre depois do aceite e da atribuição efetiva do papel PO; aceite sem atribuição não satisfaz `require_po`.
- Convite dura sete dias, usa token de uso único, admite revogação; reenvio invalida token anterior e gera novo; há rate limiting. Membership só ativa após aceite válido e verificação de e-mail (D-16).
- Guest recebe somente permissões explícitas; não herda privilégio de Master/PO/Dev.
- Alterar/revogar grants é auditado.
- A matriz cobre no mínimo tarefas/tickets, canais, arquivos/anexos, documentação e auditoria.

**Testes:** token válido/expirado/revogado/reutilizado, outro usuário aceitando, convite de PO para rascunho, aceite sem atribuição efetiva, aceite seguido de atribuição e ativação, grants por recurso, negação padrão, cross-project.

### F1-OWN-01 — Transferência de Master

**Objetivo:** transferir a administração operacional do projeto com aceite explícito.

**Dependências:** F1-MEM-02; contrato de convite/membership; D-08 para exceções.

**Critérios de aceite:**
- Futuro Master aceita explicitamente.
- Candidato atende condições de conta, membership e distinção de PO aprovadas.
- Transição é atômica: não há dois Masters ativos.
- O processo normal mantém a governança e registra oferta, aceite, ator, instantes e resultado.
- Falha/rejeição/expiração mantém Master atual.
- Transferência não altera titularidade.

**Testes:** aceite, recusa, expiração, concorrência, falha intermediária, Master/PO incompatíveis, auditoria.

### F1-OWN-02 — Transferência independente de titularidade

**Objetivo:** transferir `ownership_holder_id` por processo formal separado do Master.

**Dependências:** F1-PROJ-02; regras D-01/D-02 aprovadas.

**Critérios de aceite:**
- O titular atual inicia a transferência e não pode sair enquanto continuar titular.
- Novo titular é elegível segundo aceite/membership aprovados.
- Operação registra oferta/aceite e é auditada.
- Titular anterior perde poderes especiais após efetivação.
- Novo titular não vira Master automaticamente.
- O destinatário já deve ser membro ativo antes da transferência e deve aceitar formalmente a oferta; destinatário não membro é recusado.
- Transferência não altera criador original nem papel Master.

**Testes:** aceitação, rejeição, oferta expirada, titular tentando sair antes da transferência, concorrência, separação de titularidade/Master.

### F1-GOV-01 — `governance_limited` e designação de Master ausente

**Objetivo:** suportar ausência de Master obrigatório.

**Dependências:** F1-PROJ-02, F1-MEM-02; D-08.

**Critérios de aceite:**
- `require_master=true` + Master ausente muda estado para `governance_limited`.
- Projeto continua acessível conforme rights individuais; ações exclusivas de Master são bloqueadas.
- Alerta de ausência é criado sem duplicação excessiva.
- Titular pode designar novo Master; a designação é validada e auditada.
- Designar Master não dá ao titular acesso automático ao conteúdo.
- `require_master=false` sem Master não gera `governance_limited`.

**Testes:** ambas as flags, ações bloqueadas, titular membro/não membro, notificação única, nomeação.

### F1-GOV-02 — Modo Solo

**Objetivo:** operar um projeto com uma única pessoa sem fingir revisão independente.

**Dependências:** membership, papéis e workflow interno mínimo; regra D-05 aprovada.

**Critérios de aceite:**
- Modo Solo é metadado/política, não papel.
- Uma conta mantém apenas um papel formal.
- Revisão independente é dispensada somente pela exceção aprovada; auditoria informa a dispensa.
- Segundo membro ativo desativa Modo Solo e restaura fluxo normal.
- Não há elevação administrativa irrestrita.
- Quando a única pessoa é o criador como PO sem Master ativo, o papel formal permanece PO; não há conversão automática para Dev.
- Modo Solo não concede a matriz completa de permissões Dev/Master nem grants administrativos gerais.
- A dispensa de revisão é registrada como exceção auditada, nunca como revisão independente.
- Modo Solo não concede grants nem permissões adicionais; a pessoa mantém exatamente as permissões do papel formal.

**Testes:** projeto com uma pessoa e papel PO; dispensa; segundo membro; Master/PO obrigatórios incompatíveis; papel PO preservado; ausência de elevação de permissões; logs/auditoria.

### F1-GOV-03 — Política para ausência de PO obrigatório

**Objetivo:** aplicar a política aprovada D-03 quando projeto com PO obrigatório ficar sem PO após a ativação.

**Dependências:** F1-PROJ-02; política D-03 aprovada. A regra de criação inicial está consolidada em DEC-039.

**Critérios de aceite:**
- Estado e operações afetadas são explicitamente definidos.
- Esta tarefa trata somente de PO que fique inativo, seja removido ou perca acesso depois de o projeto estar ativo.
- Registrar estado específico de PO ausente; trabalho já autorizado pode continuar; operações que dependem de decisão do PO ficam bloqueadas.
- Não reutilizar `governance_limited`, que representa ausência de Master obrigatório.
- A criação inicial não permite Master=PO e já segue os cenários aprovados em DEC-039.
- O contrato técnico deve listar operações dependentes de PO e o mecanismo de regularização; não reutilizar `governance_limited`.

**Testes:** PO inativo/removido após ativação, conta bloqueada, substituição, disputa concorrente e auditoria. Os cenários de criação sem PO distinto são cobertos por F1-PROJ-02/03, não por este gate D-03.

### F1-TEAM-01 — Times e membership múltipla

**Objetivo:** criar times por projeto e permitir um Dev em vários times.

**Dependências:** F1-MEM-01/02.

**Critérios de aceite:**
- Time pertence a exatamente um projeto.
- Dev pode participar de mais de um time do mesmo projeto.
- Não existe cargo de líder de time.
- Master administra composição; PO não.
- Não existe associação de time entre projetos.

**Testes:** multi-team, remoção, time em projeto errado, papel incompatível, acesso cruzado.

### F1-AUTHZ-01 — Autorização e isolamento por projeto

**Objetivo:** provar que nenhum endpoint/consulta/arquivo reutiliza ou expõe dados de outro projeto.

**Dependências:** projeto, membership, roles e Guest grants.

**Critérios de aceite:**
- Backend confirma conta, membership, papel/grant, projeto e recurso.
- IDs do frontend não autorizam acesso.
- Cache/contexto é isolado por projeto e invalidado ao trocar de projeto.
- Consultas/arquivos/canais/mensagens/integrações/auditoria respeitam escopo.
- Cobertura de negação cross-project por endpoint e recurso.
- RLS não é declarada como implantada apenas pela spike; estratégia final deve ser registrada em ADR.

**Testes:** matriz positiva/negativa, IDOR, cross-project, sessão revogada, membership removida, cache entre projetos, URLs de arquivo.

### F1-AUDIT-01 — Auditoria inicial de identidade e governança

**Objetivo:** registrar alterações críticas sem segredos.

**Dependências:** identidade, projeto, membership, transferências e ciclo de vida.

**Critérios de aceite:**
- Eventos incluem ator, projeto, instante, recurso, ação e resultado.
- Registra mudanças de papéis, flags, convites, memberships, titularidade, Master, times, Modo Solo, `governance_limited`, arquivamento/exclusão/restauração e bootstrap.
- Master tem visão completa; PO/Dev/Guest têm escopos aprovados.
- Tokens/segredos e payloads sensíveis não aparecem em auditoria.
- Registros são append-only no fluxo normal de aplicação.

**Testes:** evento presente, escopo correto, ausência de segredo, falhas, filtros e permissões de leitura.

### F1-PLATFORM-01 — Bootstrap seguro e administração global separada

**Objetivo:** controlar criação/administração inicial da plataforma sem confundir com Master de projeto.

**Dependências:** F1-AUTH-01/02; definição de operação segura.

**Critérios de aceite:**
- Bootstrap não permanece aberto após uso.
- Segredo de bootstrap tem proteção/expiração/uso único conforme especificação.
- Administração global é separada de papel Master e não obtém acesso automático ao conteúdo de projeto.
- Operações administrativas globais são auditadas.
- Fluxos de suporte/exceção não criam bypass silencioso.

**Testes:** bootstrap primeiro uso, concorrência, segredo errado/reutilizado, permissão global, tentativa de acesso a conteúdo privado.

### F1-LIFE-01 — Arquivar, excluir e restaurar projeto

**Objetivo:** suportar ciclo de vida sob controle do titular atual.

**Dependências:** titularidade e política D-07 aprovada; política de retenção definitiva/exportação permanece futura.

**Critérios de aceite:**
- Somente titular atual executa arquivar/excluir/restaurar.
- Arquivado deixa de aparecer na lista ativa e permanece consultável conforme política.
- Exclusão é lógica e restaurável; não há purga automática na Fase 1; exclusão definitiva/retenção completa/exportação serão políticas posteriores.
- Dados externos no Jira/GitHub não são apagados automaticamente sem política e autorização específicas.
- Todas as operações geram auditoria.

**Testes:** titular vs não titular, arquivado/restaurado, expiração, retenção, integração externa, backup/restore.

### F1-WEB-01 — Autenticação e seleção de projeto no frontend

**Objetivo:** suportar estados de sessão e contexto de projeto sem falsos acessos.

**Dependências:** contratos F1-AUTH e F1-PROJ/F1-MEM.

**Critérios de aceite:**
- Estados loading, não autenticado, erro, conta sem projeto e lista de projetos definidos.
- Seletor mostra apenas projetos autorizados e papel atual.
- Troca de projeto atualiza contexto e limpa cache/dados anteriores.
- Controles refletem permissões, sem substituir backend.
- Estados de `governance_limited`, Solo e projeto arquivado são comunicados com clareza.

**Testes:** troca de contexto, cache, role UI, erro de API, conta vazia, projeto inacessível.

### F1-OPS-01 — Migrações, CI e hardening da fundação

**Objetivo:** validar mudanças de esquema e integração apenas no escopo da Fase 1.

**Dependências:** itens de domínio implementados.

**Critérios de aceite:**
- Migrations reversíveis/forward-safe conforme política do projeto e testadas em banco efêmero.
- Backup e restauração testados para dados da fundação.
- Suítes API, Web, Analytics (sem regressão), lint, typecheck, auditoria de dependências e secret scan aprovados.
- CI valida os contratos de cada app.
- Nenhum segredo, arquivo local ou output privado é versionado.
- Documentação de setup, operações e rollback atualizada.

**Testes:** pipeline completo; smoke; migração upgrade/downgrade em banco descartável quando viável; restore.

## 4. Dependências resumidas

```mermaid
flowchart TD
    AUTH[F1-AUTH-01/02/03] --> PROJ[F1-PROJ-01/02/03]
    PROJ --> MEM[F1-MEM-01/02/03]
    MEM --> OWN1[F1-OWN-01 Transferência Master]
    PROJ --> OWN2[F1-OWN-02 Titularidade]
    MEM --> GOV[F1-GOV-01/02/03]
    MEM --> TEAM[F1-TEAM-01]
    PROJ --> AUTHZ[F1-AUTHZ-01]
    MEM --> AUTHZ
    TEAM --> AUTHZ
    GOV --> AUDIT[F1-AUDIT-01]
    OWN1 --> AUDIT
    OWN2 --> AUDIT
    PROJ --> LIFE[F1-LIFE-01]
    OWN2 --> LIFE
    AUTH --> WEB[F1-WEB-01]
    PROJ --> WEB
    MEM --> WEB
    AUTHZ --> OPS[F1-OPS-01]
    AUDIT --> OPS
    LIFE --> OPS
```

## 5. Interfaces atuais que podem ser avaliadas na implementação

Os caminhos abaixo são pontos de inspeção, não imposição de reutilização:

- API: `apps/api/vulpes_work/modules/identity/`, `workspace/`, `governance/`, `domain/permissions.py`, `core/authorization.py`, `core/authorization_repository.py`.
- Web: `apps/web/src/features/auth/`, `features/bootstrap/`, `features/dashboard/`, `app/App.tsx`, `shared/api/`.
- Testes: `tests/api/`, `tests/conftest.py`, `tests/analytics/`.
- Migrações: `apps/api/migrations/versions/`.
- Operação/CI: `.github/workflows/`, `compose.yaml`, `infrastructure/`.

A baseline atual usa `Organization` como tenant e modelos de `Project`/`Community` que não representam todas as regras aprovadas. Essa divergência precisa ser tratada pelo desenho de domínio/migrations da Fase 1; não deve ser escondida por documentação que afirme que o domínio alvo já está implementado.

## 6. Gate de execução incremental

A Fase 1 foi autorizada em 17/12/2026 e M1 — Identidade e autenticação — está em execução. AUTH-01 e AUTH-02 foram aprovadas em 17/12/2026; os detalhes foram registrados no registro de decisões e nas ADRs 002–004. Antes dos fluxos funcionais M1, o freeze Alembic deve receber execução verde do teste PostgreSQL/RLS configurado no job API do CI; a estratégia de e-mail de desenvolvimento/teste deve ser fechada antes dos fluxos de envio. O upgrade de banco PostgreSQL preexistente em `0002` para a primeira revision funcional M1 também deve ser comprovado quando a revision existir. Os parâmetros aprovados devem ser implementados sem alteração unilateral.

Os gates de M2 a M8 são específicos e não devem bloquear M1: consulte a seção 18 da [especificação técnica](../architecture/especificacao-tecnica-fase-1-v1.2.md). D-08 pertence a M4; D-10 é necessário antes da operação correspondente em produção. A estratégia de isolamento híbrido/RLS permanece proposta técnica até ADR. A aceitação de M1 não aprova automaticamente os milestones posteriores.
