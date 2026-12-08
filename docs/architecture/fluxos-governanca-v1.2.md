# Fluxos de governança e ciclo de vida — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** fluxos conceituais normativos. Os detalhes marcados como pendentes não devem ser implementados por suposição.

## 1. Criação de projeto

O usuário cadastrado pode criar projetos privados. O criador é o titular inicial. As flags `require_master` e `require_po` são independentes. Quando `require_master = true`, o criador assume Master por padrão. Quando `require_master = false`, a ausência de Master é permitida; se não houver Master ativo e `require_po = true`, o criador pode assumir PO como seu único papel e ser o único membro do projeto. Se houver Master ativo, o PO deve ser outra pessoa. A Comunidade 1:1 é criada automaticamente junto com o Projeto, inclusive quando ele nasce em rascunho.

```mermaid
flowchart TD
    A[Conta autenticada seleciona Criar projeto] --> B[Informar nome, descrição e configurações iniciais]
    B --> C[Configurar require_master e require_po independentemente]
    C --> D[Definir criador como titular inicial]
    D --> E{require_master ativo?}
    E -->|Sim| F[Criador assume Master por padrão]
    E -->|Não| G[Master pode ficar ausente]
    F --> H{require_po ativo?}
    G --> H
    H -->|Não| I[Criar Projeto privado e Comunidade 1:1]
    I --> J[Registrar criação, papéis e auditoria]
    J --> Z[Ativar após validar as demais condições]
    H -->|Sim| K{Existe Master ativo?}
    K -->|Não| L[Criador pode assumir PO como único papel]
    L --> M[Criar Projeto privado e Comunidade 1:1]
    M --> N[Registrar atribuição de PO e auditoria]
    N --> Z
    K -->|Sim| O{Existe PO ativo distinto do Master?}
    O -->|Sim| I
    O -->|Não| P[Criar e persistir Projeto em rascunho com Comunidade 1:1]
    P --> Q[Registrar criação e estado incompleto]
    Q --> R[Convidar outra pessoa para assumir PO]
    R --> S{Convite aceito e papel PO atribuído?}
    S -->|Não| P
    S -->|Sim| T[Registrar aceite e atribuição efetiva de PO]
    T --> Z
    P --> U{require_po foi desativado antes da ativação?}
    U -->|Não| P
    U -->|Sim| V[Revalidar as demais condições obrigatórias]
    V --> W{Demais condições satisfeitas?}
    W -->|Não| P
    W -->|Sim| Z
```

**Regras de ativação:** no cenário com Master obrigatório e PO obrigatório, o criador assume Master e o Projeto é persistido como rascunho com a Comunidade 1:1. A ativação aguarda convite aceito e atribuição efetiva de PO distinto, ou a desativação de `require_po` antes da ativação seguida de revalidação das demais condições. No cenário sem Master ativo e com `require_po = true`, o criador pode ser o PO único; o projeto não fica em rascunho apenas porque possui uma pessoa. Em todos os casos, Master e PO nunca são a mesma pessoa.

**Auditoria:** registrar os eventos de criação, criação da Comunidade, convite, aceite, atribuição de PO e ativação, sem pressupor payloads ou mecanismos de implementação. A política geral de expiração, revogação, reenvio, uso único e rate limit dos convites continua pendente em D-16. O projeto em rascunho não opera como projeto ativo; a Comunidade respeita o estado e as permissões do projeto, sem acesso público implícito.

## 2. Transferência do papel Master

A transferência Master é diferente da titularidade. O novo Master deve aceitar explicitamente. O processo deve ser atômico/auditado, impedir dois Masters ativos e manter uma governança válida segundo `require_master`.

```mermaid
flowchart TD
    A[Master atual inicia transferência] --> B[Selecionar candidato compatível]
    B --> C[Validar conta, membership e papel distinto de PO]
    C --> D{Candidato aceita explicitamente?}
    D -->|Não| E[Transferência não concluída; Master atual permanece]
    D -->|Sim| F[Validar invariantes e concorrência]
    F --> G[Transação: encerrar papel atual e ativar novo Master]
    G --> H[Registrar evento, autor, aceite, horário e resultado]
    H --> I[Notificar envolvidos]
```

**Invariantes:** nunca manter dois Masters ativos; o futuro Master precisa aceitar explicitamente; Master e PO não podem ser a mesma pessoa; a operação deve ser auditável e resistente a concorrência. O processo de inatividade excepcional/recuperação do Master é uma decisão separada (D-08).

## 3. Transferência da titularidade

A titularidade é transferida independentemente do papel Master. A oferta/aceite e a exigência de membership ativa ainda são pendentes. A recomendação técnica registrada é exigir aceite explícito e membership ativa antes da transferência.

```mermaid
flowchart TD
    A[Titular atual inicia transferência formal] --> B[Selecionar futuro titular]
    B --> C[Validar conta e condições de elegibilidade]
    C --> D{Membership ativa é exigida e existe?}
    D -->|Não| E[Concluir convite/entrada antes da transferência, se regra aprovada]
    D -->|Sim| F[Apresentar oferta formal ao destinatário]
    E --> F
    F --> G{Destinatário aceita?}
    G -->|Não| H[Cancelar/expirar oferta; titular atual permanece]
    G -->|Sim| I[Validar que titular atual ainda está no projeto]
    I --> J[Transferir ownership_holder_id em operação auditada]
    J --> K[Revogar poderes especiais do titular anterior]
    K --> L[Confirmar que novo titular não recebeu Master automaticamente]
    L --> M[Registrar auditoria e notificar envolvidos]
```

**Regras aprovadas:** processo formal e independente de Master; deve ocorrer antes do titular atual sair; enquanto titular, não pode deixar o projeto; novo titular não vira Master; titular anterior perde poderes especiais; titular controla arquivamento, exclusão e restauração, mas não recebe acesso geral ao conteúdo.

**Pendente:** aceite explícito e membership ativa prévia (D-01/D-02). Recomendação: ambos obrigatórios.

## 4. Criador, titular e Master não são sinônimos

- `created_by`: registro histórico do criador original; não muda.
- `ownership_holder_id`: titular atual; pode mudar pelo fluxo formal de titularidade.
- Master: papel administrativo operacional; muda pelo fluxo de transferência Master.

A mesma conta pode começar ocupando os três conceitos, mas isso não os funde. Cada transferência altera somente sua própria dimensão, salvo decisão explícita em sentido contrário.

## 5. Ausência de Master: `governance_limited` versus ausência permitida

```mermaid
flowchart TD
    A[Verificar require_master e Master ativo] --> B{require_master?}
    B -->|Sim| C{Existe Master ativo?}
    C -->|Sim| D[Governança normal]
    C -->|Não| E[governance_limited]
    E --> F[Projeto segue acessível conforme memberships]
    F --> G[Bloquear ações exclusivas de Master]
    G --> H[Gerar alerta de ausência de Master]
    H --> I[Titular atual pode designar novo Master]
    I --> J[Validar e auditar nomeação]
    B -->|Não| K{Existe Master ativo?}
    K -->|Sim| D
    K -->|Não| L[Ausência permitida; não classificar como falha]
    L --> M[Ações exclusivas de Master ficam indisponíveis]
```

Quando Master é obrigatório e não há Master ativo, o projeto não perde acesso geral, mas fica limitado nas operações que dependem desse papel. Quando Master é opcional, a ausência não é falha, mas não cria um substituto implícito. O titular pode designar um Master quando a exigência estiver ativa e o Master estiver ausente; o titular não ganha acesso ao conteúdo só por isso.

## 6. Modo Solo e entrada de segundo membro

```mermaid
flowchart TD
    A[Projeto com uma pessoa ativa] --> B[Aplicar política Modo Solo]
    B --> C[Manter um único papel formal]
    C --> D[Executar trabalho com permissões mínimas]
    D --> E[Dispensar revisão independente por exceção explícita]
    E --> F[Registrar dispensa e responsável em auditoria]
    F --> G{Entrou segundo membro ativo?}
    G -->|Não| D
    G -->|Sim| H[Desativar Modo Solo]
    H --> I[Aplicar papéis e fluxo normal]
    I --> J[Revisão técnica independente volta a ser exigida]
```

**Aprovado:** Modo Solo não é papel; não finge peer review; a dispensa é auditada; segundo membro encerra o modo. Quando o único membro é o criador como PO, em projeto sem Master ativo porque `require_master = false`, ele permanece PO e não é convertido em Dev. Modo Solo não concede a matriz completa de permissões Dev/Master nem privilégios administrativos gerais. **Pendente (D-05):** lista exata das ações/grants mínimos permitidos. Essa pendência não altera a decisão aprovada sobre PO solo.

## 7. Mudança de papel e preenchimento de papéis obrigatórios

- A troca de papel é administrada pelo Master.
- Não pode deixar `require_master=true` sem Master, salvo fluxo de estado `governance_limited` tratado explicitamente em substituição/remoção excepcional.
- Durante a criação: se `require_po=true` e já existe Master, o projeto fica em rascunho até convite aceito e atribuição de PO distinto, ou até desativação prévia de `require_po`; se não há Master ativo, o criador pode assumir PO único.
- Depois da ativação, o que ocorre se o PO obrigatório ficar inativo, for removido ou perder acesso continua pendente em D-03; não presumir que seja o mesmo estado de rascunho nem `governance_limited`.
- Master e PO obrigatórios devem ser pessoas distintas.
- A pessoa nunca acumula dois papéis no mesmo projeto.
- Toda mudança é auditada, incluindo estado anterior/novo e justificativa quando exigida.

## 8. Arquivamento, exclusão e restauração

Somente titular atual pode arquivar, excluir e restaurar. Arquivamento remove da lista de ativos e mantém consulta conforme autorização/retenção. A definição de exclusão lógica/definitiva, retenção, janela de restauração, exportação e tratamento de dados nos sistemas externos está pendente (D-07). O diagrama definitivo de exclusão deve ser fechado após essa política; não inserir prazos arbitrários.

## 9. Convites e Guest

- Convites são privados, escopados a um projeto e geridos pelo Master (o criador pode definir configuração inicial durante a criação).
- Guest recebe grants específicos e não herda permissões amplas por padrão.
- A aceitação deve estar vinculada à conta autenticada correta e evitar uso indevido do convite.
- Expiração, revogação, reenvio, uso único, rate limits e matriz fina de Guest devem ser detalhados antes de liberar (D-06/D-16).
- Mudanças de grants e aceitação/revogação são auditadas.
