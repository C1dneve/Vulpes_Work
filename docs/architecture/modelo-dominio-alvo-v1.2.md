# Modelo de domínio conceitual — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** decisões aprovadas do produto; nomes de campos são conceituais e não constituem esquema ORM.

Este documento descreve o domínio-alvo. Não descreve o banco atual nem autoriza criar models ou migrations nesta etapa. A arquitetura efetiva pós-Fase 0 está em [`to-be.md`](to-be.md).

## 1. Princípios do domínio

1. A conta é global; o projeto é a fronteira de autorização e isolamento.
2. A mesma conta pode participar de muitos projetos, com um papel por projeto.
3. Não existe Organização empresarial obrigatória no domínio-alvo.
4. Comunidade tem relação 1:1 com Projeto.
5. Criador original, titular atual e Master são conceitos distintos.
6. Master/PO/Dev/Guest são papéis do projeto. Modo Solo é uma política operacional, não um papel.
7. Jira, GitHub e Vulpeswork mantêm fontes de verdade distintas, descritas em [`integracoes-e-fronteiras-v1.2.md`](integracoes-e-fronteiras-v1.2.md).

## 2. Entidades conceituais e responsabilidades

| Entidade | Responsabilidade | Cardinalidade/restrições principais |
|---|---|---|
| `UserAccount` | Identidade global, credenciais e fatores de autenticação associados | Pode pertencer a vários projetos; e-mail/identidade externa precisam de unicidade e associação segura |
| `Project` | Unidade privada de trabalho e isolamento | Tem 1 titular atual, 1 criador original, 0..1 Master se opcional ou 1 se obrigatório; flags `require_master` e `require_po` independentes |
| `ProjectMembership` | Vínculo de uma conta com um projeto | Um papel por pessoa/projeto; status ativo é pré-requisito de acesso; o detalhe dos estados de convite/remoção deve ser especificado |
| `ProjectInvitation` | Convite escopado a um projeto, e-mail/destinatário, papel e permissões autorizadas | Deve ser expirável, revogável, de uso controlado e auditável; detalhes em aberto |
| `GuestPermissionGrant` | Permissões customizadas do Guest por recurso/ação | Escopo sempre limitado ao projeto; deny-by-default até a matriz fina ser aprovada |
| `Community` | Área de comunicação do projeto | Exatamente 1 por Project e criada automaticamente; não agrupa projetos |
| `Team` | Agrupamento de trabalho dentro do projeto | Pertence a exatamente 1 Project |
| `TeamMembership` | Participação de pessoa membro em time | Relação N:M entre contas e Teams dentro do mesmo projeto; uma pessoa pode pertencer a vários times |
| `ProjectOwnership` (conceito ou atributo de Project) | Titularidade atual e histórico de transferências | Um titular atual; transferível por processo independente de Master |
| `MasterAssignment` (conceito ou papel em Membership) | Administração operacional do projeto | No máximo 1 Master ativo; requer aceite explícito do novo Master |
| `ProjectSettings` (ou atributos em Project) | Configurações de governança e preferências do projeto | Inclui `require_master`, `require_po` e a política Solo; sem acumular papel Master + PO |
| `ProjectJiraBinding` | Vínculo de projeto com projeto Jira | 0..1 enquanto não conectado; exatamente 1 quando integrado; um projeto Jira não pode estar ligado a mais de um projeto Vulpeswork |
| `GitHubRepositoryBinding` | Vínculo com repositório GitHub | 0..N por Project; cada conexão registra proprietário, permissões e estado |
| `ProjectAuditEvent` | Auditoria operacional/administrativa do projeto | Sempre escopado ao Project e sem tokens/segredos |
| `PlatformSecurityEvent` | Eventos de segurança/administração global | Separado da auditoria do projeto; sem acesso implícito ao conteúdo dele |
| `UserProjectPreference` | Atalhos, widgets, filtros e preferências individuais | Chave lógica por usuário e projeto; não vazam para outros projetos |

A estrutura física pode agrupar entidades ou separar módulos se isso mantiver as semânticas e as restrições. Não duplicar conceito apenas para refletir cada linha da tabela.

## 3. Diagrama — conta global e isolamento por projeto

```mermaid
flowchart TD
    U[Conta global UserAccount]
    U --> M1[Membership no Projeto A]
    U --> M2[Membership no Projeto B]
    U --> M3[Membership no Projeto C]
    M1 --> PA[Projeto A privado]
    M2 --> PB[Projeto B privado]
    M3 --> PC[Projeto C privado]
    PA --> DA[Dados, equipes, integrações e comunicação A]
    PB --> DB[Dados, equipes, integrações e comunicação B]
    PC --> DC[Dados, equipes, integrações e comunicação C]
    DA -. sem acesso implícito .- DB
    DB -. sem acesso implícito .- DC
```

A troca de projeto ativo precisa atualizar o contexto de autorização e descartar caches/dados do contexto anterior. Ser membro de A não concede acesso a B ou C.

## 4. Diagrama — Projeto, Comunidade 1:1, Times e memberships

```mermaid
erDiagram
    USER_ACCOUNT ||--o{ PROJECT_MEMBERSHIP : participates
    PROJECT ||--o{ PROJECT_MEMBERSHIP : has
    PROJECT ||--|| COMMUNITY : owns
    PROJECT ||--o{ TEAM : contains
    USER_ACCOUNT ||--o{ TEAM_MEMBERSHIP : joins
    TEAM ||--o{ TEAM_MEMBERSHIP : has
    PROJECT ||--o| PROJECT_JIRA_BINDING : connects
    PROJECT ||--o{ GITHUB_REPOSITORY_BINDING : connects
    PROJECT ||--o{ PROJECT_AUDIT_EVENT : records

    USER_ACCOUNT {
      uuid id PK
      string email
    }
    PROJECT {
      uuid id PK
      uuid created_by FK
      uuid ownership_holder_id FK
      boolean require_master
      boolean require_po
    }
    PROJECT_MEMBERSHIP {
      uuid id PK
      uuid project_id FK
      uuid user_id FK
      string role
      string status
    }
    COMMUNITY {
      uuid id PK
      uuid project_id FK,UK
    }
    TEAM {
      uuid id PK
      uuid project_id FK
    }
    TEAM_MEMBERSHIP {
      uuid id PK
      uuid team_id FK
      uuid user_id FK
    }
    PROJECT_JIRA_BINDING {
      uuid id PK
      uuid project_id FK,UK
      string jira_project_key UK
    }
    GITHUB_REPOSITORY_BINDING {
      uuid id PK
      uuid project_id FK
      string repository_node_id
    }
    PROJECT_AUDIT_EVENT {
      uuid id PK
      uuid project_id FK
      string action
    }
```

**Leitura das cardinalidades:** `Project ||--|| Community` é obrigatoriamente 1:1; `Project ||--o{ Team` é 1:N; `UserAccount` e `Project` se relacionam N:M por `ProjectMembership`; `UserAccount` e `Team` se relacionam N:M por `TeamMembership`. A ligação `Project ||--o| ProjectJiraBinding` representa somente a possibilidade proposta de configuração inicial ainda sem vínculo; a cardinalidade final aprovada é exatamente um projeto Jira por projeto Vulpeswork, e o momento de exigência é a pendência D-17.

## 5. Diagrama — criador, titular e Master

```mermaid
flowchart TB
    P[Projeto]
    C[created_by\nCriador original / histórico imutável]
    O[ownership_holder_id\nTitular atual / transferível]
    M[Membership com papel Master\nAdministração operacional]
    P --> C
    P --> O
    P --> M
    O -->|pode arquivar, excluir, restaurar| P
    O -->|pode designar Master se obrigatório e ausente| M
    M -->|administra membros, convites, times e papéis| P
    C -. não concede poderes permanentes por si só .-> P
    O -. não concede papel Master nem acesso ao conteúdo .-> M
```

Criador inicial é também o primeiro titular. Quando `require_master = true`, assume Master por padrão; quando `require_master = false`, pode deixar Master ausente e, se `require_po = true` e não houver Master ativo, assumir PO como seu único papel formal. São atribuições conceituais distintas e podem deixar de pertencer à mesma pessoa ao longo do tempo. Transferir titularidade não transfere Master.

## 6. Cardinalidades e invariantes

- `UserAccount 1:N ProjectMembership`; o conjunto de memberships fornece os projetos visíveis.
- `Project 1:N ProjectMembership`; projeto privado e memberships são a base de acesso.
- `Project 1:1 Community`; criação automática e ciclo de vida acoplado.
- `Project 1:N Team`; `Team` pertence a um único projeto.
- `UserAccount N:M Team` por `TeamMembership`; uma pessoa membro pode participar de vários times do mesmo projeto; só memberships daquele projeto são válidas.
- `Project 0..1 Master` quando Master é opcional e `1 Master` quando `require_master = true` e o projeto está em governança normal. Nunca dois Masters ativos.
- `Project 0 PO` quando PO é opcional; quando `require_po = true`, exatamente 1 PO ativo. Se houver Master ativo, o PO deve ser outra pessoa. Se `require_master = false` e não houver Master ativo, o criador pode ser o único PO e único membro do projeto.
- Uma conta não pode ter dois papéis distintos no mesmo projeto.
- Quando o único membro é o criador como PO, sem Master ativo porque `require_master = false`, o papel formal permanece PO também durante Modo Solo; não há conversão automática para Dev. Modo Solo não concede a matriz completa de permissões Dev/Master; a lista de ações/grants mínimos permanece pendente em D-05.
- Titular atual é exatamente um por projeto enquanto o projeto existir, mas pode não ser membro; poderes de titularidade não implicam leitura do conteúdo.
- O vínculo final `Project`–`Jira Project` é 1:1: um projeto Vulpeswork deve associar-se a exatamente um projeto Jira, e um Jira Project pode ligar-se a no máximo um projeto Vulpeswork. O momento em que essa associação se torna obrigatória (criação, ativação ou antes do workflow Jira) não foi definido; a possibilidade de estado inicial sem vínculo é uma proposta/gate D-17, não uma alteração da cardinalidade final aprovada.
- `Project 0..N GitHubRepositoryBinding`.

A cardinalidade máxima de PO quando `require_po = false` (D-15), o estado de PO obrigatório inativo depois da ativação (D-03), o momento de obrigatoriedade do vínculo Jira (D-17) e os detalhes de aceite de titularidade (D-01/D-02) estão pendentes. A criação inicial com PO obrigatório e criador sozinho está decidida em DEC-039.

## 7. Estados conceituais do projeto

- **Configuração incompleta/rascunho:** estado aprovado para o cenário de criação em que `require_po = true`, existe Master ativo (incluindo o criador que assume Master por padrão) e ainda não existe PO distinto. Projeto e Comunidade 1:1 são persistidos juntos nesse estado. O projeto permanece sem operar como ativo até que o convite seja aceito e o papel PO atribuído efetivamente, ou até que `require_po` seja desativado antes da ativação e as demais condições sejam revalidadas.
- **Ativo:** projeto disponível conforme membership e permissões. Se `require_master = false`, não houver Master ativo e o criador assumir PO como único papel, o projeto pode ser ativado como projeto de uma pessoa quando as demais condições estiverem satisfeitas; não exige rascunho apenas por haver um único membro.
- **`governance_limited`:** `require_master = true` e nenhum Master ativo. O projeto continua acessível sob permissões individuais, mas ações exclusivas de Master ficam bloqueadas.
- **Arquivado:** removido das listas de projetos ativos; consulta continua conforme autorização e retenção.
- **Excluído/restaurável:** política de exclusão e janela de restauração ainda pendente. Não definir prazos nesta especificação.

## 8. Limites desta especificação

Este modelo é conceitual. Não determina nomes físicos de tabelas, tipos SQL, ORM, chaves, índices, RLS, migrations ou endpoints. RLS é uma possibilidade técnica futura em avaliação; a spike isolada não comprova integração ao runtime. A modelagem física deverá ser desenhada e aprovada no trabalho de implementação da Fase 1, respeitando todos os invariantes acima.
