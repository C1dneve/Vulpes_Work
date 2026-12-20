# Modelo de domínio conceitual — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** decisões de produto aprovadas; detalhes físicos/operacionais de implementação descritos separadamente na especificação técnica da Fase 1.

Este documento descreve o domínio-alvo e não o banco atual; não comprova que as entidades estejam implementadas nem substitui os gates técnicos dos milestones. A Fase 1 foi autorizada em 17/12/2026; M1 está em execução (M1.0 validado localmente; M1.1 implementado na cópia de trabalho e em validação PostgreSQL). Consulte [`baseline-implementada-pre-fase-1.md`](baseline-implementada-pre-fase-1.md) para a baseline técnica existente e [`especificacao-tecnica-fase-1-v1.2.md`](especificacao-tecnica-fase-1-v1.2.md) para os contratos e gates de implementação.

## 1. Princípios do domínio

1. A conta é global; **Project é a fronteira de isolamento, autorização, membros, times, integrações, comunicação, preferências e auditoria**.
2. A mesma conta pode participar de vários projetos, com um único papel por projeto.
3. Organização empresarial não é raiz obrigatória de autorização.
4. Community tem relação exatamente 1:1 com Project.
5. Team pertence diretamente a exatamente um Project.
6. Criador original, titular atual e Master são conceitos distintos.
7. Master, PO, Dev e Guest são papéis do projeto. Modo Solo é política operacional e não concede permissões além do papel formal.
8. Jira é opcional para criação/ativação; gerenciamento de tickets depende de binding Jira válido. Um projeto pode conectar vários repositórios GitHub.

## 2. Entidades conceituais e responsabilidades

| Entidade | Responsabilidade | Cardinalidade/restrições principais |
|---|---|---|
| `GlobalAccount` | Identidade global, credenciais e fatores de autenticação | Participa de 0..N projetos; e-mail e identidades externas com unicidade e associação segura |
| `Project` | Unidade privada de trabalho e isolamento | Um criador, um titular atual; 0..1 Master se opcional ou 1 se obrigatório e governança válida; configuração `require_master` e `require_po` independente |
| `ProjectMembership` | Vínculo da conta com projeto | Um papel por conta/projeto; estado ativo é pré-requisito de acesso; membership criada somente após convite aceito quando houver convite |
| `ProjectRole` | Master, PO, Dev ou Guest no escopo do projeto | No máximo 1 Master; PO zero ou um se opcional, exatamente um se obrigatório e governança válida; Master e PO não podem ser a mesma pessoa |
| `ProjectInvitation` | Convite ao projeto, destinatário, papel e concessões iniciais | Validade de sete dias, token de uso único, revogável; reenvio invalida o token anterior e gera novo; rate limit; aceite e verificação de e-mail antes da membership ativa |
| `GuestPermissionGrant` | Concessão individual a Guest por recurso/ação | Deny-by-default; sem administração, times/memberships, execução por padrão ou auditoria completa |
| `Community` | Área de comunicação do projeto | Exatamente 1 por Project; criada com o projeto, inclusive em draft; não agrupa projetos |
| `Team` | Agrupamento de trabalho do projeto | Pertence diretamente a exatamente 1 Project; não pertence a Community |
| `TeamMembership` | Participação de membro em time | N:M entre ProjectMembership e Team dentro do mesmo Project; membro pode participar de vários times do mesmo projeto |
| `ProjectOwnership` | Titularidade atual e histórico de transferências | Um titular atual; destinatário deve ser membro ativo e aceitar formalmente; separado do papel Master |
| `MasterAssignment` | Administração operacional | No máximo um Master ativo; transferência normal requer aceite; recuperação excepcional tem política própria |
| `ProjectSettings` | Configurações de governança e ciclo de vida | `require_master`, `require_po`, modo Solo e estado de governança |
| `ProjectJiraBinding` | Associação com projeto Jira | 0..1 por Project; 0..1 inverso; opcional na criação/ativação; requisito para gestão de tickets |
| `GitHubRepositoryBinding` | Associação com repositório GitHub | 0..N por Project; cada binding registra proprietário, permissões e estado |
| `ProjectAuditEvent` | Eventos de identidade, membership, governança e ciclo de vida | Sempre escopado ao Project; sem tokens, segredos ou payloads sensíveis |
| `PlatformSecurityEvent` | Eventos de segurança/administração global | Separado da auditoria de projeto; não concede acesso a conteúdo privado |
| `UserProjectPreference` | Atalhos, widgets, filtros e preferências | Chave lógica por usuário/projeto; sem vazamento entre projetos |

A estrutura física pode agrupar entidades desde que preserve semântica, integridade e restrições. Não criar tabelas apenas para espelhar nomes conceituais.

## 3. Diagrama — conta global e isolamento por projeto

```mermaid
flowchart TD
    U[GlobalAccount]
    U --> M1[Membership no Projeto A]
    U --> M2[Membership no Projeto B]
    U --> M3[Membership no Projeto C]
    M1 --> PA[Projeto A privado]
    M2 --> PB[Projeto B privado]
    M3 --> PC[Projeto C privado]
    PA --> DA[Dados, times, integrações e comunicação A]
    PB --> DB[Dados, times, integrações e comunicação B]
    PC --> DC[Dados, times, integrações e comunicação C]
    DA -. sem acesso implícito .- DB
    DB -. sem acesso implícito .- DC
```

Ser membro do projeto A não concede acesso a B ou C. A troca de projeto ativo precisa atualizar o contexto de autorização e limpar/particionar caches, dados de tela, storage e jobs.

## 4. Diagrama — Project, Community, Team e memberships

```mermaid
erDiagram
    GLOBAL_ACCOUNT ||--o{ PROJECT_MEMBERSHIP : participates
    PROJECT ||--o{ PROJECT_MEMBERSHIP : has
    PROJECT ||--|| COMMUNITY : owns
    PROJECT ||--o{ TEAM : contains
    PROJECT_MEMBERSHIP ||--o{ TEAM_MEMBERSHIP : joins
    TEAM ||--o{ TEAM_MEMBERSHIP : has
    PROJECT ||--o| PROJECT_JIRA_BINDING : optionally_connects
    PROJECT ||--o{ GITHUB_REPOSITORY_BINDING : connects
    PROJECT ||--o{ PROJECT_AUDIT_EVENT : records
    GLOBAL_ACCOUNT ||--o{ PROJECT_INVITATION : receives
```

`Team` pertence diretamente a `Project`; Community não é pai de Team. TeamMembership só pode relacionar membership e team do mesmo projeto. Comunidade é criada automaticamente e existe exatamente uma por projeto.

## 5. Criador, titular e Master

- `created_by`: conta que criou o projeto; referência histórica imutável.
- `ownership_holder_id`: titular atual; transferível somente para membro ativo que aceite formalmente.
- Master: papel administrativo operacional; transferido por fluxo próprio com aceite.

O titular pode arquivar, excluir logicamente e restaurar, conforme ciclo aprovado. Se `require_master=true` e não houver Master, titular atual conduz a recuperação/designação sob regras específicas. Titularidade não concede acesso geral a mensagens, documentos, arquivos, tickets ou auditoria, nem torna titular automaticamente Master.

## 6. Cardinalidades e invariantes aprovados

- `GlobalAccount 1:N ProjectMembership`; `Project 1:N ProjectMembership`.
- `Project 1:1 Community`, criada no mesmo fluxo transacional do projeto.
- `Project 1:N Team`; cada Team pertence diretamente a um Project.
- `ProjectMembership N:M Team` por TeamMembership, sempre dentro do mesmo Project.
- `Project 0..1 Master` quando Master opcional; exatamente um quando obrigatório e governança válida. Nunca dois Masters ativos.
- PO: **0..1** quando `require_po=false`; exatamente um quando `require_po=true` e a governança estiver válida. Nunca múltiplos POs ativos. Master e PO devem ser pessoas diferentes se houver Master.
- Uma conta possui no máximo um papel por projeto.
- Se `require_master=false`, não houver Master e `require_po=true`, o criador pode ser o único PO e único membro.
- Se criador assumir Master e `require_po=true` sem PO distinto, Project e Community persistem em draft até convite aceito + atribuição de PO, ou `require_po` desativado antes da ativação.
- Transferência de titularidade requer membership ativa prévia e aceite formal do destinatário.
- Convites duram sete dias, têm token de uso único, podem ser revogados; reenvio gera token novo; membership só ativa após aceite válido e verificação de e-mail.
- Guest é deny-by-default e recebe somente grants individuais explícitos; administração, times/memberships e auditoria completa não são concedidos.
- Modo Solo preserva o papel formal e não adiciona permissões. Dispensa de revisão é exceção auditada.
- Ausência de PO obrigatório após ativação gera estado específico: trabalho autorizado continua, operações dependentes do PO bloqueiam. Não equivale a `governance_limited`.
- Ausência de Master obrigatório pode gerar `governance_limited`; ausência de Master opcional é permitida e não cria substituto.
- Jira binding é opcional para criação/ativação e necessário para habilitar gerenciamento de tickets. A relação é 0..1 nos dois sentidos; um Jira Project não pode estar ligado a mais de um projeto Vulpeswork.
- `Project 0..N GitHubRepositoryBinding`.
- Fase 1 contempla arquivamento, exclusão lógica e restauração; não existe purga automática. Exclusão definitiva, retenção integral e exportação dependem de política posterior.
- Recuperação excepcional de Master é distinta da transferência comum; requer verificação reforçada e auditoria. Prazos de inatividade/espera são parâmetros ainda pendentes.

## 7. Estados conceituais do projeto

- **Draft/configuração incompleta:** `require_po=true`, existe Master ativo e não existe PO distinto válido; convites/ajustes de governança podem ser realizados, mas o projeto ainda não está ativo.
- **Active:** projeto disponível segundo memberships e permissões; Jira pode estar ausente, mas ticket management permanece indisponível até binding válido.
- **`governance_limited`:** `require_master=true` e nenhum Master ativo; ações exclusivas de Master bloqueadas e alerta emitido.
- **PO missing:** `require_po=true` e nenhum PO ativo após ativação; trabalho previamente autorizado continua, operações dependentes de decisão do PO são bloqueadas.
- **Archived:** retirado das listas de projetos ativos; consulta conforme autorização e política aplicável.
- **Soft-deleted/restorable:** exclusão lógica efetuada pelo titular; restauração permitida; sem purge automático.

Os estados `governance_limited` e `PO missing` são distintos, podem ter efeitos diferentes e não devem ser reduzidos a uma única flag booleana.

## 8. Limites desta especificação

Este modelo é conceitual. Nomes físicos de tabelas, tipos SQL, chaves, índices, triggers/constraints, RLS, migrations e endpoints estão detalhados como proposta técnica na especificação da Fase 1 e precisam de aprovação antes da implementação. A existência de código legado com `Organization` não muda a fronteira de domínio aprovada, mas a migração exige plano próprio e evidência.
