# Fluxos de governança e ciclo de vida — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** regras de produto aprovadas; apenas parâmetros operacionais de recuperação excepcional de Master permanecem pendentes.

## 1. Criação e ativação de projeto

O usuário autenticado cria um projeto privado. É criado exatamente um registro de Community por Project, inclusive enquanto o projeto estiver em draft. `require_master` e `require_po` são independentes. Com Master obrigatório, o criador assume Master por padrão. Com Master opcional e sem Master ativo, se PO for obrigatório, o criador pode ser o PO único e membro único. Se houver Master ativo e `require_po=true`, o PO deve ser uma pessoa diferente; sem PO distinto, Project e Community persistem em draft até convite aceito + atribuição efetiva de PO, ou até `require_po` ser desativado antes da ativação e as demais condições revalidadas.

```mermaid
flowchart TD
    A[Conta autenticada cria projeto] --> B[Configura require_master e require_po]
    B --> C[Criar Project + Community 1:1 em transação]
    C --> D[Definir criador como titular]
    D --> E{require_master?}
    E -->|Sim| F[Criador assume Master]
    E -->|Não| G[Master opcional/ausente]
    F --> H{require_po?}
    G --> H
    H -->|Não| I[Validar e ativar]
    H -->|Sim| J{Há Master ativo?}
    J -->|Não| K[Criador pode assumir PO único]
    K --> I
    J -->|Sim| L{Existe PO distinto ativo?}
    L -->|Sim| I
    L -->|Não| M[Manter draft]
    M --> N[Convidar pessoa para PO]
    N --> O{Convite válido aceito e PO atribuído?}
    O -->|Não| M
    O -->|Sim| I
    M --> P{require_po desativado antes da ativação?}
    P -->|Não| M
    P -->|Sim| Q[Revalidar condições]
    Q --> I
```

Convites têm validade de sete dias, token de uso único, revogação, reenvio com token novo e rate limiting. Membership só se torna ativa após aceite válido e verificação de e-mail. Todo evento de criação, convite, aceite, atribuição e ativação é auditado.

## 2. Transferência do papel Master

A transferência Master é diferente de titularidade. O novo Master deve satisfazer as condições de conta/membership e ser pessoa distinta do PO; deve aceitar explicitamente. A transição é atômica, impede dois Masters ativos e gera auditoria. Rejeição, expiração ou falha mantêm o Master atual.

## 3. Transferência de titularidade — D-01/D-02 aprovadas

A titularidade é independente do papel Master. O destinatário precisa ser membro ativo do projeto antes do início da transferência e aceitar formalmente a oferta. Não existe transferência unilateral silenciosa.

```mermaid
flowchart TD
    A[Titular atual inicia oferta] --> B[Seleciona outro membro ativo]
    B --> C[Validar elegibilidade e membership ativa]
    C --> D[Enviar oferta formal]
    D --> E{Destinatário aceita formalmente?}
    E -->|Não| F[Cancelar/expirar oferta; titular atual permanece]
    E -->|Sim| G[Revalidar titular atual e membership]
    G --> H[Atualizar titularidade atomicamente]
    H --> I[Revogar poderes especiais do titular anterior]
    I --> J[Não conceder Master automaticamente]
    J --> K[Auditar e notificar envolvidos]
```

Invariantes: titular atual não pode sair enquanto titular; a transferência deve ocorrer antes da saída; titular anterior perde poderes especiais; novo titular não vira Master; titular sem membership não recebe acesso privado ao conteúdo.

## 4. Criador, titular e Master

- `created_by`: criador original, imutável.
- `ownership_holder_id`: titular atual, transferível por fluxo formal.
- Master: papel administrativo operacional, transferido por fluxo separado.

Uma mesma pessoa pode começar ocupando conceitos distintos, mas as permissões e transições são independentes.

## 5. Ausência de Master — `governance_limited`

Se `require_master=true` e não houver Master ativo, o projeto entra em `governance_limited`: continua acessível segundo memberships/permissões individuais, ações exclusivas de Master são bloqueadas e alerta é emitido. O titular atual conduz a designação/recuperação permitida, sob verificação e auditoria, sem receber acesso automático ao conteúdo se não for membro. Se `require_master=false`, ausência de Master é permitida e não cria substituto implícito.

## 6. Ausência de PO — D-03 aprovada

Se `require_po=true` e o projeto ficar sem PO depois de ativado, registra-se estado específico de PO ausente. Trabalho que já foi autorizado pode continuar; operações que dependem de decisão do PO ficam bloqueadas até regularização. Esse estado não é `governance_limited` e não deve bloquear indiscriminadamente toda a execução. A especificação técnica da Fase 1 deverá mapear de forma explícita as operações dependentes de PO.

## 7. Modo Solo — D-05 aprovada

Modo Solo é política operacional, não papel. A pessoa mantém apenas as permissões do papel formal e não recebe grants adicionais. Pode existir dispensa explícita de revisão independente, com auditoria; não se registra peer review fictício. Quando entra segundo membro ativo, Modo Solo termina e as regras normais voltam. Se a pessoa for PO único sem Master por `require_master=false`, mantém PO.

## 8. Recuperação excepcional de Master — D-08

A recuperação é separada da transferência normal. A titularidade atual conduz o processo conforme as regras de governança. São obrigatórias verificação reforçada, trilha de auditoria e separação entre recuperação excepcional e fluxo normal. Administração global não recebe acesso automático a mensagens, arquivos ou conteúdo privado. Os parâmetros de inatividade, período de espera e nível operacional de verificação devem ser propostos e fechados antes de implementar este fluxo.

## 9. Times e membership

- Time pertence diretamente a um Project.
- Master administra times e sua composição; PO não administra memberships/times.
- Um Dev pode participar de vários times do mesmo projeto.
- Não existe papel de líder de time.
- TeamMembership nunca vincula pessoa a time de outro projeto.

## 10. Arquivamento, exclusão lógica e restauração — D-07 aprovada

Somente titular atual pode arquivar, excluir logicamente e restaurar. Arquivamento retira o projeto da lista de ativos; consulta residual segue autorização. A exclusão lógica é restaurável. Não há purga automática na Fase 1. Exclusão definitiva, política completa de retenção e exportação são decisões posteriores. Dados externos Jira/GitHub não são apagados automaticamente pelo lifecycle interno.

## 11. Jira e estado do projeto — D-17 aprovada

Projeto pode ser criado e ativado sem Jira. O gerenciamento de tickets só é habilitado depois de associação válida com um projeto Jira exclusivo. A ausência de Jira não impede autenticação, seleção de projeto ou funções de fundação.

## 12. Auditoria mínima de governança

Registrar ator, projeto, ação, estado anterior/novo quando aplicável, resultado, instante e referência de correlação para: criação/ativação, convites/aceites/revogações, alterações de papel, transferências, recuperação, estados Master/PO ausente, entrada/saída de Modo Solo, teams, arquivamento, exclusão lógica e restauração. Nunca registrar token bruto, credencial ou payload sensível.
