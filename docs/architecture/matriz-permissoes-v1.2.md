# Matriz de permissões — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Estado:** regras gerais aprovadas; detalhamento técnico de algumas ações de recursos futuros será refinado no milestone correspondente sem contrariar esta matriz.

## 1. Princípios de decisão

- Autorização é contextual ao projeto e ao recurso, e é validada no backend.
- O papel é definido por projeto; uma conta tem somente um papel por projeto.
- Interface não é controle de segurança. IDs enviados pelo frontend não provam acesso.
- `require_master` e `require_po` são independentes. Há no máximo um Master e no máximo um PO; `require_po=true` exige exatamente um PO em governança válida.
- Titularidade é um conjunto de poderes específicos, não um papel Master alternativo.
- Guest é deny-by-default e usa permissões individuais.
- Modo Solo não adiciona permissões ao papel formal da pessoa.

## 2. Matriz funcional por papel

Legenda: **Sim** = permitido pela regra-base; **Não** = negado; **Condicional** = exige atribuição, contexto ou grant específico.

| Recurso / ação | Master | PO | Dev | Guest | Titular sem membership |
|---|---|---|---|---|---|
| Administrar memberships, convites e papéis | Sim | Não | Não | Não | Não |
| Criar/administrar times e composição | Sim | Não | Não | Não | Não |
| Criar ticket pelo Vulpeswork (Fase 2) | Sim | Não | Não | Não | Não |
| Ler tickets | Conforme membership | Conforme membership | Conforme membership | Condicional: leitura autorizada | Não |
| Editar ticket e anexos | Sim | Sim | Não no modo normal | Não por padrão; grant específico | Não |
| Executar tarefa | Não no modo normal | Não | Condicional: atribuída/assumida | Não por padrão | Não |
| Revisar trabalho de Dev | Não no modo normal | Não | Condicional: designado e diferente do autor | Não por padrão | Não |
| Aprovar definitivamente entrega | Sim | Não | Não | Não | Não |
| Ler documentação | Conforme membership | Conforme membership | Conforme membership | Condicional: leitura autorizada | Não |
| Editar documentação/cards | Sim | Sim | Não por padrão | Não por padrão; grant específico se recurso aceitar | Não |
| Ler informações gerais | Conforme membership | Conforme membership | Conforme membership | Condicional: informação autorizada | Não |
| Ler anexos | Conforme membership e recurso | Conforme membership e recurso | Conforme membership e recurso | Condicional: grant específico | Não |
| Comentar | Conforme autorização do recurso | Conforme autorização do recurso | Conforme autorização do recurso | Condicional: grant específico | Não |
| Ler mensagens/canais | Canais permitidos pelo papel e membership | Canais permitidos pelo papel e membership | Canais permitidos pelo papel e membership | Condicional: somente canais autorizados | Não |
| Criar canais | Sim | Não | Não | Não | Não |
| Publicar Avisos | Sim | Não | Não | Não | Não |
| Criar mensagens privadas | Conforme política do canal | Conforme política do canal | Conforme política do canal | Somente canais autorizados | Não |
| Ver central de alertas | Sim | Sim | Não por padrão | Não por padrão | Não |
| Configurar regras de alerta | Sim | Sim | Não por padrão | Não | Não |
| Auditoria completa do projeto | Sim | Não | Não | Não | Não |
| Histórico próprio/contextual | Conforme papel e necessidade | Conforme papel e necessidade | Próprias atividades e contexto de participação | Não por padrão | Não |
| Arquivar/excluir logicamente/restaurar projeto | Não pelo papel isolado | Não | Não | Não | Sim, somente como titular atual |
| Designar novo Master em recuperação permitida | Não automaticamente | Não | Não | Não | Sim, titular atual, conforme governança |
| Ler conteúdo de projeto | Conforme membership | Conforme membership | Conforme membership | Somente grants explícitos | Não automaticamente |
| Ler mensagens privadas de terceiros | Não automaticamente | Não automaticamente | Não automaticamente | Não automaticamente | Não |

## 3. Guest — política aprovada D-06

Guest tem permissões **individuais**, não um perfil amplo predefinido. A ausência de grant significa negação.

| Recurso | Política Guest |
|---|---|
| Informações gerais | Leitura conforme autorização explícita |
| Documentação | Leitura conforme autorização explícita |
| Tickets | Leitura conforme autorização explícita |
| Anexos | Somente com autorização explícita para o recurso |
| Mensagens | Somente canais autorizados |
| Comentários | Somente com autorização explícita |
| Execução de tarefas | Negada por padrão |
| Administração | Sempre negada |
| Times e memberships | Sempre negado |
| Auditoria completa | Sempre negada |

Os grants devem ser avaliados por projeto, recurso e ação. Guest não herda permissões de Master, PO ou Dev. A configuração inicial pode ser definida durante a criação do projeto; alterações posteriores seguem a autoridade administrativa do projeto e geram auditoria.

## 4. Regras especiais de governança

| Condição | Comportamento aprovado |
|---|---|
| `require_master=true`, Master ativo | Governança normal, observadas as demais permissões |
| `require_master=true`, sem Master ativo | `governance_limited`; ações exclusivas de Master bloqueadas; alerta; recuperação/designação conforme D-08 |
| `require_master=false`, sem Master | Ausência permitida; operações exclusivas de Master indisponíveis; sem substituto implícito |
| `require_po=true`, PO ativo e distinto do Master ativo (se houver) | Regra atendida |
| `require_po=false` | Zero ou um PO ativo; nunca múltiplos |
| `require_po=true`, criador PO único sem Master porque `require_master=false` | Regra atendida; projeto pode ser ativado se demais condições estiverem satisfeitas |
| `require_po=true`, criação com Master ativo e sem PO distinto | Projeto e Community persistem em draft; aguarda convite aceito + atribuição de PO, ou `require_po=false` antes de ativar e revalidar |
| `require_po=true`, PO ausente após ativação | Estado específico de PO ausente; trabalho já autorizado continua; operações dependentes do PO bloqueadas; não equivale a `governance_limited` |
| Master e PO na mesma pessoa | Inválido; recusar operação |
| Papel muda e vaga obrigatória | Recusar ou executar transição governada que preserve a regra |
| Segundo membro ativo entra em projeto Solo | Modo Solo termina e regras normais retornam |

## 5. Modo Solo — política aprovada D-05

Modo Solo não é papel nem grant adicional. A pessoa mantém exatamente as permissões do papel formal. Não pode receber privilégios de outro papel por estar sozinha, como criar tickets quando isso não integra seu papel ou aprovar a própria entrega fora das regras formais. A dispensa de revisão independente é uma exceção operacional explícita e auditada; nunca registrar uma revisão fictícia. A entrada de segundo membro encerra o Modo Solo.

## 6. Titularidade e recuperação de Master

- Transferência de titularidade exige destinatário que já seja membro ativo e aceite formal.
- Novo titular não vira Master automaticamente; titular anterior perde poderes especiais após transferência.
- Titular não recebe acesso ao conteúdo privado por ser titular sem membership.
- Recuperação excepcional de Master é separada da transferência normal, conduzida pelo titular atual conforme governança, exige verificação reforçada e auditoria.
- Os parâmetros de inatividade/espera e verificação do processo excepcional continuam pendentes e devem ser aprovados antes da implementação.
- Administração global não obtém acesso automático ao conteúdo privado.

## 7. Convites e membership

- Validade do convite: sete dias.
- Token de uso único, revogável e armazenado de forma segura (hash no desenho técnico).
- Reenvio gera token novo e invalida o anterior.
- Rate limiting e proteção contra abuso são obrigatórios.
- Membership ativa somente após aceite válido e verificação de e-mail.

## 8. Requisitos de autorização verificáveis

1. Backend valida conta ativa, membership, projeto, papel/grant e recurso em todas as operações protegidas.
2. IDs do frontend não autorizam acesso.
3. Consultas e comandos carregam contexto do projeto explícito e validado.
4. Cache e permissões são particionados por projeto e invalidados em remoção/troca de contexto.
5. Anexos/URLs temporárias exigem autorização e expiração.
6. Convites não criam membership ativa antes do aceite válido e da verificação exigida.
7. Alterações de papel, titularidade, governança e grants Guest geram auditoria.
8. Tokens, credenciais e payloads sensíveis não entram em logs/auditoria.
9. RLS ainda não é requisito de produto nem controle comprovado no runtime; estratégia técnica exige ADR e testes reais.

## 9. Pendências delimitadas

- D-08: parâmetros operacionais para inatividade, espera e verificação reforçada na recuperação excepcional de Master.
- Visibilidade exata de alguns eventos do histórico contextual de Dev e Guest deve ser refinada por recurso, sem ampliar permissões acima desta matriz.
- Ações detalhadas de cada grant Guest e seus controles de interface/API devem ser mapeados nos contratos da feature, preservando deny-by-default.
