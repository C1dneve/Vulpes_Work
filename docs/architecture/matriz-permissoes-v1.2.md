# Matriz de permissões — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** base normativa aprovada; granularidade Guest, Modo Solo e visibilidade fina de alguns recursos ainda pendentes.

## 1. Princípios de decisão

- Autorização é sempre contextual ao projeto e ao recurso.
- O papel é definido por projeto; uma conta tem somente um papel por projeto.
- Toda operação protegida é validada no backend. Interface não é controle de segurança.
- `require_master` e `require_po` são independentes. Há no máximo um Master; `require_po=true` exige exatamente um PO ativo. Se houver Master ativo, PO deve ser outra pessoa; se não houver Master ativo porque `require_master=false`, o criador pode ser o único PO e membro do projeto.
- Titularidade é um conjunto de poderes especiais, não um papel Master alternativo.
- Guest recebe permissões explicitamente selecionadas; padrão deny-by-default.
- Modo Solo é uma exceção operacional mínima e auditada, não ampliação irrestrita de poderes.

## 2. Matriz funcional por papel

Legenda: **Sim** = aprovado; **Não** = vedado; **Condicional** = depende de contexto/atribuição/permissão explícita; **Pendente** = precisa de decisão fina antes de implementar.

| Recurso / ação | Master | PO | Dev | Guest | Titular sem membership |
|---|---|---|---|---|---|
| Administrar memberships, convites e papéis | Sim | Não | Não | Não | Não |
| Criar/administrar times e composição | Sim | Não | Não | Não | Não |
| Criar ticket pelo Vulpeswork | Sim (Fase 2) | Não | Não | Não por padrão | Não |
| Editar ticket e anexos | Sim | Sim | Não no modo normal | Condicional | Não |
| Executar tarefa | Não no modo normal | Não | Condicional: atribuída/assumida | Não por padrão; Pendente | Não |
| Revisar trabalho de Dev | Não no modo normal | Não | Condicional: designado, não autor | Não por padrão | Não |
| Aprovar definitivamente entrega | Sim | Não | Não | Não | Não |
| Criar/editar cards e documentação | Sim | Sim | Não por padrão | Condicional | Não |
| Criar canais | Sim | Não | Não | Não | Não |
| Ler canal Geral | Sim | Sim | Sim | Condicional | Não |
| Ler Avisos | Sim | Sim | Sim | Condicional | Não |
| Publicar Avisos | Sim | Não | Não | Não | Não |
| Canal de time | Supervisão | Não por padrão | Membros do time | Condicional explícito | Não |
| Canal privado adicional | Supervisão conforme regra do Master | Conforme grant | Conforme grant | Conforme grant | Não |
| Fixar mensagem em canal sob supervisão | Sim | Não | Não | Não | Não |
| Editar própria mensagem | Sim | Sim | Sim | Condicional | Não |
| Ver central de alertas | Sim | Sim | Não por padrão | Não por padrão | Não |
| Configurar regras de alerta | Sim | Sim | Não por padrão | Não por padrão | Não |
| Auditoria completa do projeto | Sim | Não | Não | Não | Não |
| Histórico operacional/produto | Sim | Sim | Escopo próprio e colaboração | Conforme grant | Não |
| Arquivar/excluir/restaurar projeto | Não pelo papel isolado | Não | Não | Não | Sim, apenas como titular atual |
| Designar novo Master se obrigatório e ausente | Não por ser Master atual; segue regra de governança | Não | Não | Não | Sim, titular atual |
| Ler conteúdo do projeto | Conforme membership | Conforme membership | Conforme membership | Somente grants | Não automaticamente |
| Ler mensagens privadas de terceiros | Não automaticamente | Não automaticamente | Não automaticamente | Não automaticamente | Não |

## 3. Responsabilidades por papel

### Master

Administra a composição do projeto e das equipes; cria convites, altera papéis e permissões Guest; cria canais; supervisiona canais; cria tickets (Fase 2), pode editar tickets/anexos e documentação; vê alertas e auditoria completa; faz a aprovação final. No modo normal, não executa tarefa nem revisão técnica.

### PO

Pode editar tickets/anexos (Fase 2), criar/editar documentação e cards informativos, acompanhar produto/planejamento, ver alertas e configurar regras de alerta. Não cria tickets, administra membros/times, executa ou revisa tarefas de desenvolvimento, nem aprova definitivamente.

### Dev

Executa trabalho atribuído, assume tarefas da fila do time e pode revisar trabalho de outro Dev de qualquer time se formalmente designado. Nunca revisa o próprio trabalho. Não cria/edita tickets no modo normal e vê auditoria limitada às próprias atividades e ao contexto necessário.

### Guest

Não herda permissões de Master/PO/Dev. O projeto concede permissões selecionáveis por ação/recurso. O Master administra a matriz; o criador pode configurar a inicial durante criação. A matriz detalhada é pendente; até aprovada, negar acesso não concedido expressamente.

### Titular sem membership

Pode executar apenas operações de titularidade: arquivar, excluir e restaurar; e, quando `require_master = true` e o projeto estiver sem Master, designar um novo Master. Não ganha automaticamente visibilidade de mensagens, documentos, arquivos, tickets ou auditoria operacional.

## 4. Regras especiais de governança

| Condição | Comportamento autorizado |
|---|---|
| `require_master=true`, Master ativo | Operação normal, observadas as demais permissões |
| `require_master=true`, sem Master ativo | `governance_limited`; ações exclusivas de Master bloqueadas; alerta; titular pode designar novo Master; mudança auditada |
| `require_master=false`, sem Master | Ausência permitida; não classificar como falha; operações exclusivas de Master indisponíveis |
| `require_po=true`, PO ativo e distinto do Master ativo (se houver) | Regra atendida |
| `require_master=false`, sem Master ativo, `require_po=true` e criador como PO único/membro único | Regra atendida; projeto pode ser ativado se as demais condições estiverem satisfeitas |
| Criação com Master ativo e `require_po=true`, ainda sem PO distinto | Persistir Projeto e Comunidade 1:1 em rascunho; aguardar convite aceito e atribuição efetiva de PO, ou desativar `require_po` antes da ativação e revalidar as demais condições |
| `require_po=true`, PO fica ausente/inativo depois da ativação | Política específica pendente (D-03); não equiparar automaticamente a `governance_limited` |
| Master e PO apontam para mesma pessoa | Inválido; a operação deve ser recusada |
| Papel muda e vaga papel obrigatório | Recusar até que a transição preserve a regra de obrigatoriedade |
| Segundo membro ativo ingressa em projeto Solo | Desativar Modo Solo e retornar às regras normais |
| Projeto sem Master, Master opcional | Não disponibilizar ações exclusivas de Master sem inventar substituto |

## 5. Modo Solo

A pessoa mantém somente um papel formal. Se for o criador como PO único, sem Master ativo porque `require_master=false`, permanece PO também durante Modo Solo; não é convertida em Dev. Uma exceção auditada permite dispensar a revisão independente — nunca registrar uma revisão fictícia. Modo Solo não concede a matriz completa de permissões Dev ou Master, nem permissões administrativas irrestritas. A lista exata das ações/grants mínimos permitidos permanece pendente em D-05. Não alterar por esta decisão as permissões normais de PO, Dev ou Master.

## 6. Administração global

Administração global é separada dos papéis de projeto. Suas responsabilidades podem incluir contas/bloqueios, saúde operacional, métricas técnicas globais, limites/planos e suporte. Não concede acesso automático a projetos, mensagens privadas ou conteúdo de arquivo. Qualquer mecanismo excepcional futuro deverá ser justificado, limitado e auditado.

## 7. Requisitos de autorização verificáveis

1. Backend valida conta ativa, membership ativa, projeto e recurso em todas as operações protegidas.
2. Frontend não é fonte de autorização; IDs não provam acesso.
3. Consultas e comandos carregam o contexto do projeto explícito e validado.
4. Cache de dados e permissões é particionado por projeto e invalidado na troca de contexto.
5. Anexos/URLs temporárias não são acessíveis sem nova autorização e expiração.
6. Convites não ativam membership até aceitação/validação previstas no fluxo.
7. Alterações de papéis, titularidade, flags de governança e grants de Guest geram auditoria.
8. Tokens, credenciais e payloads sensíveis não são incluídos em logs/auditoria.
9. RLS não é requisito decidido nem pode ser alegada como aplicada no runtime com base somente na spike.

## 8. Decisões pendentes vinculadas

- Guest: permissões individuais, perfis, canais, mensagens, anexos, documentação e auditoria — D-06.
- Modo Solo: permissões mínimas — D-05.
- PO ausente/inativo — D-03.
- Cardinalidade máxima de PO opcional — D-15.
- Titular sem membership e aceite do destinatário — D-01/D-02.
- Visibilidade exata do histórico de Dev e convidados — fechar em especificação de recursos, preservando os limites normativos acima.
