# Integrações e fronteiras de responsabilidade — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** fronteiras e fontes de verdade aprovadas; adaptadores e mecanismos de resiliência são recomendações até serem implementados.

## 1. Fontes de verdade

| Informação | Fonte oficial | Responsabilidade do Vulpeswork |
|---|---|---|
| Conta global, credenciais locais, sessão e preferências | Vulpeswork | Identidade, autenticação, sessão, preferências e vínculo seguro Google |
| Membership, papel, Guest grants, titularidade e governança | Vulpeswork | Autoridade do projeto e trilha de auditoria |
| Campos nativos de tickets/Issues do Jira | Jira | Interface, contexto interno e sincronização bidirecional |
| Execução, revisão técnica, aprovação final, dúvidas e devolutivas | Vulpeswork | Estado e evidência de fluxo interno |
| Repositórios, branches, commits e PRs | GitHub | Exibição, associação, validações e ações autorizadas |
| Mensagens, canais, documentação e alertas próprios | Vulpeswork | Conteúdo, acesso, retenção e auditoria conforme políticas |
| Dados operacionais globais da plataforma | Vulpeswork | Monitoramento e suporte sem abrir conteúdo de projeto automaticamente |

## 2. Jira: cardinalidade e sincronização

- Um projeto Vulpeswork pode ter zero ou um binding Jira; quando conectado, associa-se a exatamente um projeto Jira.
- Um projeto Jira pode estar associado a, no máximo, um projeto Vulpeswork.
- Jira não é obrigatório para criar nem ativar um projeto. O gerenciamento de tickets só é habilitado após associação válida com Jira (D-17).
- Uma mesma instância/site Jira Cloud pode fornecer vários projetos Jira a diferentes projetos Vulpeswork.
- A autorização/conexão do site pode ser reutilizada tecnicamente; vínculo de projeto continua exclusivo.
- Jira Cloud é o primeiro alvo; Jira Data Center fica para uma fase futura.
- Campos nativos do ticket têm Jira como fonte oficial. Tickets criados no Vulpeswork são criados também no Jira; tickets criados no Jira são importados/sincronizados.
- Alterações nativas feitas no Jira devem ser refletidas no Vulpeswork.
- Vulpeswork não permite que conflito de sincronização sobrescreva silenciosamente o estado de um lado.

### Diagrama — integração Jira bidirecional

```mermaid
flowchart LR
    V[Vulpeswork]
    J[Jira Cloud Project]
    V -->|Criar/atualizar campos nativos autorizado| J
    J -->|Issues e campos nativos: fonte oficial| V
    V -->|Execução, revisão, aprovação, dúvidas e auditoria internos| V
    J -->|Webhook/polling/evento externo| S[Processamento de sincronização]
    S -->|Validar origem, mapear, deduplicar e aplicar| V
    V -->|Conflito ou divergência| C[Reconciliação / resolução explícita]
    C --> V
    C --> J
```

**Importante:** o bloco de processamento representa arquitetura conceitual, não prova que webhooks, polling ou reconciliação estejam implementados. Recomendações para a implementação: webhooks quando disponíveis, processamento idempotente, chave de idempotência, retentativas com backoff, tratamento de rate limit e reconciliação periódica.

## 3. GitHub: múltiplos repositórios por projeto

- Um projeto Vulpeswork pode conectar vários repositórios GitHub.
- A instalação/autorização deve registrar quais organizações/repositórios concederam acesso e com quais escopos.
- Avaliar GitHub App como mecanismo principal; pedir apenas permissões mínimas.
- Master pode conectar repositórios externos aos quais tenha acesso, desde que o proprietário/organização conceda permissão.
- Leitura de eventos, sugestões e geração de textos devem ser separadas de operações que escrevem no repositório.
- Operações de escrita (por exemplo, criar branch ou PR) exigem autorização explícita e evento de execução auditável.

### Fronteira proposta para a autorização GitHub

1. Conta Vulpeswork autentica o usuário.
2. Backend confirma membership e papel no projeto.
3. Integração confirma instalação/autorização do repositório solicitado.
4. A ação determina escopo mínimo (read ou write) e pede autorização/confirmacão adicional quando aplicável.
5. O gateway executa somente no repositório autorizado.
6. Resultado, ator, projeto, repositório, operação e status são auditados sem token ou segredo.

A autorização detalhada, eventos e escopos mínimos estão pendentes (D-12). Não implementar nessa preparação.

## 4. Fluxo de tarefas, atribuição, revisão e aprovação

O fluxo funcional completo pertence à Fase 2. A fundação conceitual para a implementação é:

- Master cria ticket no Vulpeswork somente quando o projeto possui binding Jira válido; o projeto Jira associado recebe o ticket.
- Tarefa pode ser atribuída a time, Dev individual ou ambos.
- Se time + Dev, Dev pertence ao time.
- Dev executa e envia para revisão.
- Revisor é Dev diferente do autor, inclusive de outro time.
- Reprovação exige justificativa e retorna ao autor.
- Aprovação técnica segue para aprovação final exclusiva do Master.
- Reprovação do Master exige justificativa e devolve para ajuste; nova entrega exige nova revisão técnica.
- Modo Solo dispensa peer review por exceção explícita e auditada.

### Diagrama — atribuição time/Dev e revisão/aprovação

```mermaid
flowchart TD
    A[Master cria ticket no Vulpeswork] --> B[Jira cria Issue nativa]
    B --> C{Forma de atribuição}
    C -->|Time| D[Fila do time]
    C -->|Dev| E[Responsável individual]
    C -->|Time + Dev| F[Validar Dev como membro do time]
    D --> G[Dev assume]
    E --> H[Dev executa]
    F --> H
    G --> H
    H --> I[Enviar para revisão técnica]
    I --> J[Dev revisor diferente do autor]
    J --> K{Aprovação técnica?}
    K -->|Não| L[Justificativa obrigatória e devolução]
    L --> H
    K -->|Sim| M[Aprovação final Master]
    M --> N{Master aprova?}
    N -->|Não| O[Justificativa obrigatória e devolução]
    O --> H
    N -->|Sim| P[Registrar aprovação e atualizar Jira conforme mapeamento]
    H -. exceção Modo Solo .-> Q[Dispensa auditada de revisão independente]
    Q --> M
```

O critério objetivo de mudança que invalida a revisão está pendente (D-09). A aprovação deve referenciar a evidência/versão aprovada, como commit, árvore, branch ou PR conforme solução a especificar.

## 5. Autenticação e serviços de identidade

- Cadastro aberto, login por e-mail/senha e Google.
- Verificação de e-mail e recuperação de senha pelo Vulpeswork.
- Associação segura entre conta local e conta Google; não vincular contas somente por coincidência de endereço sem validação de controle.
- Conta global participa de vários projetos privados.
- Administração global é separada do papel Master.
- Bootstrap inicial deve ser seguro, limitado, expirável e auditado; não deixar caminho de criação de administrador permanentemente aberto.

Os detalhes de provedor, sessões, recuperação, rate limits, bloqueios e confirmação de conta devem ser especificados no backlog da Fase 1. A camada OIDC existente na API atual não equivale a todo o fluxo alvo aprovado.

## 6. Comunicação e mensagens

A Comunidade é a área escrita do projeto, com relação 1:1. Canais: Geral (leitura geral), Avisos (leitura geral/publicação Master), canais de time e canais privados com concessão explícita. Somente Master cria canais e supervisiona a Comunidade.

Chamadas de voz/vídeo, reuniões e compartilhamento de tela não fazem parte do escopo inicial. Mensagens privadas globais 1:1 são futuras após a estrutura base; grupos privados ficam para futuro distante. Master e administrador global não recebem acesso automático às mensagens privadas. Edição pelo autor deve ser identificada; exclusão preserva auditoria.

## 7. Arquivos e armazenamento

- Planejar armazenamento de objetos, não binários diretamente no PostgreSQL como padrão.
- Verificação antimalware/validação antes de liberar conteúdo.
- Acesso por projeto e recurso, com URLs temporárias.
- Definir limite, quota, retenção, portabilidade e exclusão desde o início.
- Não presumir que a camada atual de evidências esgota o futuro módulo de arquivos.

## 8. Fronteiras técnicas recomendadas

A arquitetura técnica atual é um Modular Monolith com FastAPI/Python e módulos por feature, e não deve ser confundida com os conceitos de domínio ainda a implementar. Recomenda-se preservar portas/adaptadores para Jira e GitHub, separar fontes de verdade, manter transações e idempotência no backend e não introduzir microsserviços ou módulos vazios sem necessidade demonstrada.

RLS permanece uma alternativa/spike isolada. A regra D-17 aprovada estabelece que a associação Jira é opcional para criação e ativação, mas obrigatória para habilitar gerenciamento de tickets. A política final de isolamento deve ser escolhida por critérios de segurança, auditabilidade, complexidade operacional e capacidade de provar ausência de acesso cruzado; não por tendência tecnológica.
