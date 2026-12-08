# Registro de decisões de produto — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Fonte normativa:** `docs/DOCUMENTO_GERAL.md` V1.2 e decisões explícitas do Prompt Mestre Pré-Fase 1 v1.1.

Este registro consolida decisões sem substituir a fonte normativa. **Aprovado** significa decisão explícita do mantenedor. **Proposto** é recomendação técnica sem aprovação. **Pendente** é questão aberta. **Substituído** identifica entendimento antigo que deixou de valer.

## 1. Decisões aprovadas

| ID | Decisão | Estado | Consequência principal |
|---|---|---|---|
| DEC-001 | Conta é global e pode participar de vários projetos privados | Aprovado | Membership e papel precisam estar no escopo do projeto |
| DEC-002 | Projeto é a fronteira central de dados, autorização, membros, equipes, integrações e comunicação | Aprovado | Sem associação implícita entre projetos; não exigir Organização empresarial |
| DEC-003 | Cadastro aberto; qualquer usuário cadastrado pode criar projetos | Aprovado | Criação de projeto e titularidade são fluxos de primeira classe |
| DEC-004 | Papéis de projeto são Master, PO, Dev e Guest; uma pessoa tem um papel por projeto | Aprovado | Papel não é global; Guest tem grants próprios |
| DEC-005 | `require_master` e `require_po` são independentes | Aprovado | Não assumir que Master/PO sempre são obrigatórios |
| DEC-006 | No máximo um Master; ausência permitida quando `require_master=false` | Aprovado | Ações exclusivas do Master ficam indisponíveis se não houver Master opcional |
| DEC-007 | Quando `require_master=true` e não há Master, o projeto fica `governance_limited` | Aprovado | Projeto permanece acessível conforme direitos; ação Master bloqueada e alerta gerado |
| DEC-008 | Quando `require_po=true`, deve existir exatamente um PO ativo; se houver Master ativo, o PO deve ser outra pessoa. Sem Master ativo porque `require_master=false`, o criador pode ser o único PO e membro | Aprovado | Master e PO nunca se acumulam; o PO solo não é convertido em Dev |
| DEC-009 | Criador original, titular atual e Master são conceitos distintos | Aprovado | `created_by`, `ownership_holder_id` e papel Master representam responsabilidades separadas |
| DEC-010 | Criador é titular inicial; titularidade é transferível formalmente, separada de Master | Aprovado | Transferência deve ocorrer antes da saída do titular atual |
| DEC-011 | Titular controla arquivamento, exclusão e restauração, sem obter acesso geral/Master automaticamente | Aprovado | Poder de titularidade é mínimo e não é membership implícita |
| DEC-012 | Titular pode designar Master quando Master obrigatório está ausente | Aprovado | Designação validada e auditada; titular não recebe conteúdo do projeto automaticamente |
| DEC-013 | Comunidade é criada automaticamente e tem relação 1:1 com projeto | Aprovado | Não pode agrupar projetos nem representar empresa |
| DEC-014 | Uma pessoa membro pode pertencer a vários times do mesmo projeto; time pertence a um projeto | Aprovado | Membership de time é N:M com Devs, dentro do projeto |
| DEC-015 | Atribuição pode ser a time, Dev, ou ambos; Dev simultâneo deve pertencer ao time | Aprovado | Fila por time e responsabilidade individual coexistem |
| DEC-016 | Não existe papel de líder de time | Aprovado | Master administra estrutura e composição |
| DEC-017 | Master administra membros, convites, papéis e times | Aprovado | PO não administra membership/time |
| DEC-018 | Master e PO não executam nem revisam tarefas de desenvolvimento no modo normal; Master aprova ao final | Aprovado | Revisão técnica é feita por Dev diferente do autor |
| DEC-019 | Dev pode revisar trabalho de outro time quando designado, nunca o próprio | Aprovado | Elegibilidade depende de autoria, papel e projeto, não somente de time |
| DEC-020 | Modo Solo é política operacional, não papel; revisão independente pode ser dispensada por exceção auditada | Aprovado | Não criar aprovação fictícia; segundo membro encerra o modo |
| DEC-021 | Administração global é separada de Master e não recebe acesso automático ao conteúdo de projetos | Aprovado | Suporte/admin global não é bypass de autorização |
| DEC-022 | Um projeto Vulpeswork liga-se a exatamente um projeto Jira; Jira Project liga-se a no máximo um Vulpeswork | Aprovado | Uma instância Jira Cloud pode ter vários projetos mapeados |
| DEC-023 | Jira Cloud primeiro; Jira Data Center fica para fase futura | Aprovado | Evitar compatibilidade antecipada |
| DEC-024 | Jira é fonte oficial dos campos nativos de tickets; Vulpeswork mantém workflow interno | Aprovado | Sincronização e conflitos explícitos |
| DEC-025 | Um projeto Vulpeswork pode ter vários repositórios GitHub | Aprovado | Cada repositório tem identidade, permissões e estado próprios |
| DEC-026 | GitHub App será avaliada como mecanismo principal de autorização | Aprovado como direção de avaliação | A solução detalhada e os escopos ainda não foram aprovados |
| DEC-027 | Operações de escrita no GitHub exigem autorização explícita e auditoria | Aprovado | Sugestão de texto e escrita são capacidades separadas |
| DEC-028 | Comunicação de trabalho é escrita; sem chamadas de voz/vídeo/reuniões/compartilhamento de tela no escopo inicial | Aprovado | Não replicar integralmente Teams/WhatsApp/Discord nesta etapa |
| DEC-029 | Comunidade tem Geral, Avisos, canais de time e canais privados explicitamente concedidos | Aprovado | Só Master cria canais e supervisiona; Avisos: leitura geral, publicação Master |
| DEC-030 | Master e admin global não têm acesso automático a mensagens privadas | Aprovado | Privacidade independente da supervisão de canais |
| DEC-031 | Autor pode editar própria mensagem com indicador; exclusão deixa auditoria | Aprovado | Retenção e exportação precisam de política |
| DEC-032 | Mensagens privadas globais 1:1 são futuras; grupos privados ficam para futuro distante | Aprovado | Não incluir grupos na primeira versão de comunicação |
| DEC-033 | Homepage usa lua complementar e atalhos personalizáveis por usuário/projeto, sem limite fixo de quatro | Aprovado | Atalhos podem apontar apenas para áreas autorizadas |
| DEC-034 | PO pode ver alertas e configurar regras de alerta | Aprovado | Alertas não são apenas leitura para PO |
| DEC-035 | Dashboards têm preferências pessoais; templates podem ser compartilhados sem partilhar automaticamente preferências | Aprovado | Widgets mantêm fonte, filtros, período, config e posição |
| DEC-036 | Analytics legado em Streamlit permanece durante migração gradual para React | Aprovado | Não descartar a lógica útil existente |
| DEC-037 | Arquivos devem usar armazenamento de objetos, validação/antimalware e URLs temporárias | Aprovado | Binários não devem ser armazenados em PostgreSQL como padrão |
| DEC-038 | Tema escuro padrão, raposa orgânica principal, lua complementar e efeitos discretos | Aprovado | Paleta-base `#09171F`, `#CEA17A`, `#3E4E5A` |
| DEC-039 | Criação com PO obrigatório e criador sozinho: se o criador assume Master e falta PO distinto, persistir Projeto e Comunidade 1:1 como rascunho até convite aceito e atribuição efetiva de PO, ou desativar `require_po` antes da ativação; se `require_master=false` e não há Master ativo, o criador pode ser PO único e membro único, com ativação permitida se as demais condições forem válidas | Aprovado | D-04 resolvido; Modo Solo não converte PO em Dev; grants mínimos de Solo (D-05) e PO inativo após ativação (D-03) continuam pendentes |

## 2. Recomendações técnicas propostas e recomendações absorvidas por decisões

| ID | Proposta | Estado | Justificativa/impacto |
|---|---|---|---|
| PROP-001 | Exigir aceite explícito e membership ativa do destinatário para transferência de titularidade | Proposto | Evita titularidade unilateral sem acesso operacional; D-01/D-02 |
| PROP-002 | Manter em rascunho o projeto com `require_po=true` não satisfeito quando o criador já ocupa Master e precisa de PO distinto | Absorvida por DEC-039 | Aprovada somente para esse cenário; não se aplica ao PO único do criador quando não há Master ativo |
| PROP-003 | Negar por padrão todo Guest grant não selecionado | Proposto | Reduz privilégio excessivo; D-06 |
| PROP-004 | Usar armazenamento de objetos isolado por projeto, com URLs temporárias de curta duração | Recomendado tecnicamente | Minimiza exposição de binários e links permanentes |
| PROP-005 | Usar eventos idempotentes, retries e reconciliação para integrações | Recomendado tecnicamente | Resiliência a rate limit, duplicação e eventos perdidos |
| PROP-006 | Avaliar GitHub App com escopos mínimos por instalação | Recomendado tecnicamente | Evita credenciais amplas por usuário; implementação permanece futura |
| PROP-007 | Tratar a ausência de PO obrigatório em estado/política específica, sem copiar `governance_limited` automaticamente | Proposto | Regras de continuidade diferentes podem ser necessárias; D-03 |
| PROP-008 | Vincular aprovação técnica a uma referência imutável de versão do código | Proposto | Permite detectar mudança posterior que invalida evidência; D-09 |

## 3. Decisões pendentes

| ID | Questão | Prioridade de decisão | Impacto |
|---|---|---|---|
| D-01 | Aceite explícito do destinatário na transferência de titularidade | Gate Fase 1 | Evita transferência unilateral; recomenda-se sim |
| D-02 | Membership ativa prévia do novo titular | Gate Fase 1 | Define elegibilidade e acesso futuro; recomenda-se sim |
| D-03 | Comportamento se PO obrigatório fica inativo/removido/perde conta | Gate Fase 1 | Define estado e remediação de governança PO |
| D-05 | Ações/grants mínimos exatos permitidos pelo Modo Solo | Gate Fase 1 | Evita concessão ampla; não reabre o papel PO único já aprovado quando não há Master ativo |
| D-06 | Matriz fina de Guest e perfis configuráveis | Gate Fase 1 para ativar Guest | Define acesso a recursos, canais, anexos e auditoria |
| D-07 | Retenção, exclusão definitiva, janela de restauração e exportação | Gate Fase 1 para habilitar exclusão/restauração | Define ciclo de vida e recuperação de dados |
| D-08 | Inatividade prolongada, indisponibilidade e recuperação de Master | Gate Fase 1 para fluxo excepcional | Evita takeover sem evidência forte |
| D-09 | Critério objetivo para invalidar revisão após mudança no código | Antes da Fase 2 | Validade da aprovação técnica |
| D-10 | Provedor SMTP, limites de anexos e quotas | Antes de uso de produção | Operação de e-mail/armazenamento |
| D-11 | Suporte Jira Data Center | Antes de priorizar suporte futuro | Compatibilidade de API e instalação |
| D-12 | GitHub App: autorização, escopos e eventos | Antes da Fase 5 | Segurança de repositórios |
| D-13 | Mensagens privadas 1:1: edição, exclusão, retenção e exportação | Antes da Fase 4 | Privacidade e governança de mensagens |
| D-14 | Biblioteca de componentes/widgets e contratos de templates de dashboard | Antes da Fase 7 | Compatibilidade e segurança de widgets |
| D-15 | Cardinalidade máxima de PO quando `require_po=false` | Antes de implementar atribuição de PO | Incerteza herdada da V1.1 |
| D-16 | Convites: expiração, revogação, reenvio, uso único, rate limit; autenticação/recuperação | Antes de liberar onboarding Fase 1 | Segurança de conta e membership |
| D-17 | Em que momento o vínculo obrigatório 1:1 com Jira deve ser exigido (criação, ativação ou antes do workflow Jira)? | Especificação da criação/ativação na Fase 1 e integração na Fase 2 | O requisito final 1:1 está aprovado, mas o momento da associação não foi definido; recomenda-se permitir configuração inicial pendente e exigir vínculo antes de habilitar o workflow Jira, sujeito a aprovação |

## 4. Registros substituídos ou não normativos

- A afirmação da V1.1/README antigo de que todo projeto deve ter exatamente um Master em todos os estados foi substituída por `require_master` independente e ausência opcional permitida.
- A suposição de que criador, titular e Master são sempre a mesma pessoa foi substituída por três conceitos separados.
- Qualquer interpretação de Community como agrupador de vários projetos foi substituída pela relação 1:1.
- A formulação antiga de quatro atalhos fixos na homepage foi substituída por atalhos personalizáveis sem limite fixo de quatro.
- A arquitetura `Organization`/tenant do código atual é baseline técnica existente, não decisão de domínio-alvo.
- `docs/archive/DECISOES_TECNICAS_ANTERIORES.md` permanece histórico; ADRs antigos (inclusive RLS) não prevalecem sobre a V1.2.

## 5. Relação com outras fontes

- Fonte normativa do produto: [`../DOCUMENTO_GERAL.md`](../DOCUMENTO_GERAL.md).
- Modelo de domínio: [`../architecture/modelo-dominio-alvo-v1.2.md`](../architecture/modelo-dominio-alvo-v1.2.md).
- Permissões: [`../architecture/matriz-permissoes-v1.2.md`](../architecture/matriz-permissoes-v1.2.md).
- Fluxos: [`../architecture/fluxos-governanca-v1.2.md`](../architecture/fluxos-governanca-v1.2.md).
- Integrações: [`../architecture/integracoes-e-fronteiras-v1.2.md`](../architecture/integracoes-e-fronteiras-v1.2.md).
- Arquitetura técnica atual: [`../architecture/to-be.md`](../architecture/to-be.md).
