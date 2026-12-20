# Vulpeswork — Documento Geral de Planejamento

> **Documento de referência do produto, funcionalidades, experiência e identidade visual**\
> **Versão:** 1.2 — consolidação normativa do domínio, governança, permissões e roadmap\
> **Data:** 08/12/2026\
> **Status:** decisões explícitas do mantenedor incorporadas; políticas finas e decisões operacionais específicas permanecem abertas e estão registradas na seção 22.

---

## Como interpretar este documento

Este documento reúne a visão do Vulpeswork, as decisões de produto aprovadas, a identidade visual e o roadmap. É a fonte normativa do produto. Em caso de divergência, prevalecem as decisões explícitas do prompt de consolidação V1.2; em seguida, este documento; depois, os demais documentos; por último, o código atual, que representa apenas a implementação existente.

Os estados usados na documentação são: **aprovado** (decisão do mantenedor), **proposto** (recomendação técnica ainda não aprovada), **pendente** (decisão necessária), e **substituído** (registro histórico que deixou de ser normativo). A baseline técnica implementada antes da Fase 1 está descrita separadamente em `docs/architecture/baseline-implementada-pre-fase-1.md`; ela não deve ser confundida com o domínio-alvo nem com a arquitetura proposta.

Para evitar confusão entre aprovação de uma ideia e prontidão para desenvolvimento, são utilizadas três distinções:

- **Aprovado no escopo:** a funcionalidade faz parte da visão planejada do Vulpeswork e deve permanecer no roadmap.
- **Planejado para fase futura:** a ideia foi aprovada, mas não faz parte necessariamente da primeira versão utilizável.
- **Decisão técnica em aberto:** a finalidade da funcionalidade está definida, mas detalhes como comportamento, permissões, integração ou tecnologia ainda precisam ser especificados.

A aprovação do escopo não significa que todas as funcionalidades devam ser implementadas simultaneamente. A prioridade é construir uma base confiável, validar os fluxos centrais e evoluir por fases.

## Sumário

1. [Visão do produto](#1-visão-do-produto)
2. [Conceitos, conta global e isolamento por projeto](#2-conceitos-conta-global-e-isolamento-por-projeto)
3. [Papéis, titularidade e matriz de permissões](#3-papéis-titularidade-e-matriz-de-permissões)
4. [Mapa de módulos e telas](#4-mapa-de-módulos-e-telas)
5. [Tarefas, Jira e fluxo de revisão](#5-tarefas-jira-e-fluxo-de-revisão)
6. [Homepage e informações do projeto](#6-homepage-e-informações-do-projeto)
7. [Calendário e planejamento](#7-calendário-e-planejamento)
8. [Comunicação e comunidade](#8-comunicação-e-comunidade)
9. [Notificações e e-mail](#9-notificações-e-e-mail)
10. [Alertas e saúde do projeto](#10-alertas-e-saúde-do-projeto)
11. [GitHub e ferramentas para desenvolvimento](#11-github-e-ferramentas-para-desenvolvimento)
12. [Central de automações](#12-central-de-automações)
13. [Indicadores e dashboards](#13-indicadores-e-dashboards)
14. [Experiência de trabalho e produtividade](#14-experiência-de-trabalho-e-produtividade)
15. [Gestão, documentação e evolução do projeto](#15-gestão-documentação-e-evolução-do-projeto)
16. [Assistente inteligente](#16-assistente-inteligente)
17. [Identidade visual e design system](#17-identidade-visual-e-design-system)
18. [Integrações, sincronização e fontes de verdade](#18-integrações-sincronização-e-fontes-de-verdade)
19. [Segurança, privacidade e governança](#19-segurança-privacidade-e-governança)
20. [Roadmap de implementação por fases](#20-roadmap-de-implementação-por-fases)
21. [Decisões aprovadas](#21-decisões-aprovadas)
22. [Decisões ainda em aberto](#22-decisões-ainda-em-aberto)
23. [Critérios gerais de qualidade](#23-critérios-gerais-de-qualidade)
24. [Glossário](#24-glossário)

---

## 1. Visão do produto

O **Vulpeswork** é uma plataforma para centralizar e automatizar o trabalho de equipes de desenvolvimento. Seu objetivo é reunir, em uma experiência única, atividades que hoje exigem alternância entre ferramentas como Jira e GitHub, além de oferecer recursos próprios de comunicação, documentação, acompanhamento, revisão, gestão e automação.

O Vulpeswork **não pretende substituir o Jira nem o GitHub**. A proposta é complementar essas ferramentas e oferecer uma camada unificada, de modo que a equipe consiga realizar e acompanhar grande parte do trabalho cotidiano sem precisar alternar constantemente entre diversas plataformas.

O sistema também terá funcionalidades próprias, que não dependem de uma cópia do Jira ou do GitHub: comunicação, documentação de projeto, notificações, auditoria, fluxo interno de revisão e aprovação, preferências pessoais, painéis e automações.

### 1.1 Objetivos principais

- Centralizar a visão do projeto, tarefas, prazos, documentação, comunicação, indicadores e pendências.
- Automatizar operações do Jira e do GitHub por meio das APIs e mecanismos de integração disponíveis.
- Oferecer um fluxo interno de execução, revisão técnica e aprovação final de entregas.
- Permitir vários projetos por conta, com papéis diferentes em cada projeto.
- Permitir vários repositórios GitHub associados a um mesmo projeto do Vulpeswork.
- Reduzir trabalho repetitivo, como criar nomes de branches, mensagens de commit e descrições de Pull Requests.
- Melhorar a rastreabilidade de decisões, alterações, bloqueios, revisões e entregas.
- Dar visibilidade a pendências, riscos, alertas e atividades recentes.
- Reunir a comunicação da equipe dentro do projeto, com canais e mensagens privadas.
- Oferecer uma experiência organizada, consistente e visualmente reconhecível.

### 1.2 Princípios do produto

1. **Uma experiência centralizada:** o usuário deve conseguir acompanhar e executar o trabalho cotidiano sem precisar alternar entre várias ferramentas.
2. **Integração sem duplicação desnecessária:** Jira e GitHub continuam sendo responsáveis pelos dados que já administram; o Vulpeswork mantém seus próprios dados e complementa os serviços externos.
3. **Rastreabilidade:** ações importantes devem ter autor, data, contexto e resultado registrados.
4. **Permissões por projeto:** o papel de uma pessoa pode mudar de um projeto para outro.
5. **Automação com transparência:** o usuário deve saber o que será criado, alterado ou enviado antes de uma operação importante.
6. **Controle humano:** ações sensíveis ou irreversíveis exigem autorização compatível com o papel do usuário; a automação não deve contornar permissões.
7. **Experiência funcional:** efeitos visuais e animações não podem prejudicar legibilidade, navegação ou velocidade.
8. **Evolução por fases:** funcionalidades aprovadas podem ser entregues gradualmente, sem exigir que tudo esteja pronto no primeiro lançamento.
9. **Contexto preservado:** conversas, decisões, revisões e documentos devem permanecer ligados aos projetos e itens a que se referem.

---

## 2. Conceitos, conta global e isolamento por projeto

### 2.1 Conceitos centrais

- **Conta global:** identidade única da pessoa no Vulpeswork. Não pertence a um projeto e pode participar de vários.
- **Projeto:** fronteira independente de dados, autorização, membros, times, integrações, comunicação, preferências e auditoria.
- **Membership:** vínculo ativo ou em outro estado explicitamente definido entre uma conta e um projeto. O papel é sempre associado a esse vínculo/projeto.
- **Comunidade:** área de comunicação de um projeto. A relação conceitual é exatamente 1:1; não representa empresa e não agrupa projetos.
- **Time:** grupo pertencente a um único projeto. Um Dev pode participar de mais de um time do mesmo projeto.
- **Papel:** Master, PO, Dev ou Guest, definido por projeto. Uma pessoa tem somente um papel por projeto.
- **Criador original:** conta que criou o projeto; a referência histórica é imutável (`created_by`, nome conceitual).
- **Titular atual:** pessoa que detém os poderes específicos de titularidade do projeto; é transferível (`ownership_holder_id`, nome conceitual).
- **Master:** papel administrativo operacional do projeto. É distinto do criador e do titular.
- **Integração Jira:** vínculo de um projeto Vulpeswork com exatamente um projeto Jira.
- **Repositório conectado:** repositório GitHub associado ao projeto. Um projeto pode possuir vários.

### 2.2 Conta global e projetos privados

- Cada pessoa possui uma conta global.
- O cadastro é aberto; qualquer conta cadastrada pode criar projetos próprios.
- Projetos são privados. Uma pessoa recebe acesso a um projeto somente por criação ou convite válido; não existe associação implícita por empresa, domínio de e-mail ou participação em outro projeto.
- Uma conta pode participar de vários projetos, criados por ela ou por outras pessoas, e ter papéis diferentes em cada um.
- Papéis, memberships, times, integrações, dados e preferências operacionais são escopados ao projeto.
- Projetos de empresas diferentes não compartilham dados nem acesso por associação implícita.
- Não existe uma entidade Organização obrigatória no domínio-alvo e não deve ser introduzido um agrupador empresarial como pré-requisito.
- Um agrupador futuro de projetos (workspace, portfólio ou empresa) pode ser avaliado posteriormente, mas não altera o isolamento independente dos projetos.

### 2.3 Criação de projeto e configuração inicial

1. A pessoa seleciona criar projeto e informa nome, descrição e configurações iniciais.
2. O criador torna-se o titular inicial.
3. As exigências de Master e PO são configuradas de forma independente (`require_master` e `require_po`, nomes conceituais).
4. Quando `require_master = true`, o criador assume Master por padrão.
5. Quando `require_master = false`, a ausência de Master é permitida. Se não houver Master ativo e `require_po = true`, o criador pode assumir PO como seu único papel formal e ser o único membro; se todas as demais condições estiverem satisfeitas, o projeto pode ser ativado sem exigir uma segunda pessoa apenas para preencher PO. Se houver Master ativo, o PO deve ser outra pessoa.
6. **Master obrigatório e PO obrigatório, com o criador sozinho:** como o criador assume Master e não pode acumular PO, o projeto é criado e persistido como rascunho/configuração incompleta. A Comunidade 1:1 também é criada nesse momento. O criador pode convidar outra pessoa para PO; o projeto só pode ser ativado depois que a pessoa aceitar o convite e assumir efetivamente o papel de PO.
7. Antes da ativação, o mantenedor pode desativar `require_po`; nesse caso, as demais condições são revalidadas e o projeto pode ser ativado sem PO obrigatório.
8. Enquanto o projeto estiver em rascunho, não opera como projeto ativo. O acesso e a operação da Comunidade respeitam o estado e as permissões do projeto; não existe acesso público implícito.
9. Uma mesma pessoa nunca acumula Master e PO. A relação Projeto–Comunidade permanece 1:1 em todos os estados, inclusive durante a configuração incompleta.
10. Limites de projetos por conta podem ser associados a planos futuros, mas não fazem parte da regra funcional inicial.

A política de convites está aprovada (D-16): validade de sete dias, token de uso único, revogação, reenvio com geração de novo token, rate limiting e membership somente após aceite válido. A ativação de membership também depende da verificação de e-mail prevista no fluxo de identidade.

### 2.4 Comunidade 1:1 e ciclo de vida

- Cada projeto possui exatamente uma Comunidade.
- A Comunidade é criada automaticamente com o projeto e acompanha seu ciclo de vida.
- A semântica 1:1 é obrigatória; a implementação pode optar por entidade física separada ou área/módulo associado, desde que não duplique conceitos.
- A Comunidade não representa uma empresa e não agrupa vários projetos.
- O projeto pode ser arquivado, excluído logicamente e restaurado; somente o titular atual pode executar essas operações.
- O arquivamento retira o projeto da lista de projetos ativos, mantendo consulta conforme autorização.
- A Fase 1 não fará purga automática. Exclusão definitiva, política completa de retenção e exportação serão definidas em política própria posterior.
- Dados externos em Jira/GitHub não são apagados automaticamente pelo ciclo de vida do projeto sem política e autorização específicas.

### 2.5 Times e composição

- Um time pertence a exatamente um projeto.
- Uma pessoa pode participar de vários times dentro do mesmo projeto.
- Não existe cargo de líder de time.
- O Master administra a estrutura de times e as memberships; PO não administra membros ou times.
- A atribuição a um time coloca a tarefa na fila do time; um Dev elegível pode assumir a responsabilidade individual.
- A tarefa pode ser atribuída a um Dev diretamente ou simultaneamente a um time e a um Dev.
- Quando time e Dev forem definidos juntos, o Dev deve ser membro ativo do time indicado.
- Um Dev designado como revisor pode revisar trabalho de outro time, desde que não seja o autor da implementação.

### 2.6 Repositórios GitHub

Um projeto Vulpeswork pode possuir vários repositórios GitHub. Cada vínculo deverá identificar repositório, proprietário, permissões concedidas e estado da integração. O usuário deverá conseguir relacionar branches, commits e Pull Requests ao repositório correto. A autorização por GitHub App será avaliada como mecanismo principal, sem implementação nesta preparação.

---

## 3. Papéis, titularidade e matriz de permissões

Existem quatro categorias de papel de projeto: **Master**, **PO**, **Dev** e **Guest**. Modo Solo é uma política operacional, não um quinto papel. Administração global da plataforma é separada dos papéis de projeto.

### 3.1 Regras de cardinalidade e atribuição

- Uma pessoa possui somente um papel por projeto.
- O mesmo usuário pode possuir papéis diferentes em projetos distintos.
- Um projeto admite no máximo um Master ativo.
- `require_master` e `require_po` são configurações independentes.
- Quando `require_master = true`, deve haver um Master ativo; quando ausente, o projeto entra em `governance_limited`.
- Quando `require_master = false`, a ausência de Master é permitida e não caracteriza falha de governança; ações exclusivas de Master ficam indisponíveis.
- Quando `require_po = true`, deve existir exatamente um PO ativo. Se houver Master ativo, PO e Master devem ser pessoas diferentes. Se `require_master = false` e não houver Master ativo, o criador pode ser o único PO e único membro do projeto.
- Master e PO nunca são acumulados pela mesma pessoa.
- O papel não é global; a autorização é avaliada no contexto do projeto e do recurso.
- O Master é o único responsável por administrar membros, convites, papéis e composição dos times. O criador pode configurar permissões iniciais durante a criação; mudanças operacionais posteriores seguem a autoridade do Master.

Quando `require_po = false`, o projeto pode ter zero ou um PO ativo; múltiplos POs simultâneos são proibidos (D-15). Quando `require_po = true` e a governança estiver válida, deve existir exatamente um PO ativo.

### 3.2 Criador, titularidade e Master são conceitos distintos

| Conceito | Semântica | Mutabilidade | Poderes |
|---|---|---|---|
| Criador original (`created_by`) | Pessoa que iniciou a criação do projeto | Imutável | Referência histórica; não conserva poderes apenas por ter criado |
| Titular atual (`ownership_holder_id`) | Pessoa responsável pela titularidade do projeto | Transferível por processo formal | Arquivar, excluir e restaurar; designar novo Master quando `require_master` estiver ativo e não houver Master |
| Master | Papel administrativo operacional | Transferível por fluxo próprio | Administrar membros, convites, papéis, times, canais e realizar aprovação final de entregas |

A titularidade inicial é atribuída ao criador. Transferir titularidade não transfere Master. O novo titular não se torna Master automaticamente. O titular anterior perde os poderes especiais de titularidade após a transferência. A transferência deve ocorrer antes de o titular atual deixar o projeto; enquanto mantiver a titularidade, ele não pode sair.

O titular não recebe permissões gerais de Master nem acesso irrestrito a conteúdo, mensagens ou documentos. Se não for membro do projeto, mantém somente os poderes específicos de titularidade. A transferência exige que o destinatário já seja membro ativo do projeto e aceite formalmente a oferta (D-01/D-02); não existe transferência unilateral silenciosa.

### 3.3 Matriz inicial de permissões

| Capacidade | Master | PO | Dev | Guest |
|---|---|---|---|---|
| Administrar membros, convites, papéis e times | Sim | Não | Não | Não |
| Criar tickets via Vulpeswork | Sim | Não | Não | Não por padrão |
| Editar tickets/anexos | Sim | Sim | Não no modo normal | Conforme permissões selecionadas |
| Executar tarefas de desenvolvimento | Não no modo normal | Não | Sim, quando atribuído | Não por padrão; somente se política explícita permitir |
| Revisar tecnicamente trabalho de Dev | Não no modo normal | Não | Sim, quando designado e diferente do autor | Não por padrão |
| Aprovar definitivamente entrega | Sim | Não | Não | Não |
| Criar documentação/cards informativos | Sim | Sim | Não por padrão | Conforme permissões selecionadas |
| Editar própria mensagem | Sim, como autor | Sim, como autor | Sim, como autor | Conforme permissão e autoria |
| Criar canais | Sim | Não | Não | Não |
| Supervisionar canais do projeto | Sim | Não | Não | Não |
| Publicar em Avisos | Sim | Não | Não | Não |
| Configurar regras de alertas | Sim | Sim | Não por padrão | Não |
| Ver central de alertas | Sim | Sim | Não por padrão | Não |
| Ver auditoria | Completa no projeto | Operacional e produto | Ações próprias, tarefas/revisões em que participa e contexto necessário | Eventos autorizados |
| Arquivar/excluir/restaurar projeto | Não pelo papel isolado; somente se também for titular | Não | Não | Não |
| Acessar mensagens privadas de terceiros | Não automaticamente | Não automaticamente | Não automaticamente | Não automaticamente |

Guest recebe permissões individuais, explicitamente concedidas e negadas por padrão (D-06). Informações gerais, documentação e tickets são acessíveis somente conforme autorização; anexos e comentários exigem concessão específica; mensagens ficam limitadas aos canais autorizados. Execução de tarefas é negada por padrão. Administração, times/memberships e auditoria completa são sempre negados ao papel Guest. Não existe herança implícita de permissões de Master, PO ou Dev.

### 3.4 Master

- Administra membros, convites, papéis e composição dos times.
- Cria tickets no Vulpeswork (a partir da Fase 2) e pode editar tickets e anexos.
- Pode criar/manter documentação e cards informativos.
- Cria canais e supervisiona canais do projeto.
- Pode publicar no canal Avisos, acessível para leitura por todos os membros.
- Visualiza a central de alertas e tem a visão completa da auditoria do projeto.
- Não executa tarefas de desenvolvimento nem realiza revisão técnica no fluxo normal.
- Realiza a aprovação final das entregas.
- Pode transferir a função Master por processo próprio, com aceitação explícita do futuro Master e auditoria.

### 3.5 PO — Product Owner

- Pode editar tickets e anexos, mas não criar tickets pelo Vulpeswork.
- Não administra membros, convites, papéis ou times.
- Pode criar/editar documentação e cards informativos.
- Não executa tarefas nem realiza revisão técnica de desenvolvimento no modo normal.
- Acompanha épicos, User Stories, entregas e itens que precisam de atualização.
- Visualiza a central de alertas e pode configurar regras de alertas.
- Não substitui o Master na aprovação final.

### 3.6 Dev

- Executa tarefas atribuídas a si ou assumidas a partir da fila do time.
- Não cria nem edita tickets no modo normal.
- Pode registrar dúvidas e apontamentos no contexto do ticket.
- Envia entregas para revisão técnica.
- Pode revisar tarefas de qualquer time quando formalmente designado, desde que seja diferente do autor da implementação.
- Não revisa o próprio trabalho.
- Visualiza auditoria relacionada às próprias atividades, atribuições e revisões em que participa, além do contexto necessário à colaboração.

### 3.7 Guest

Guest é uma categoria de papel com permissões individuais e limitadas, não uma versão implícita de Dev ou PO. A autorização é configurada por projeto e validada no backend. Aplicam-se as regras aprovadas em D-06: informações gerais, documentação e tickets somente em leitura e conforme concessão; anexos e comentários somente com autorização específica; mensagens somente em canais autorizados; execução de tarefas negada por padrão; administração, gestão de times/memberships e auditoria completa negadas. Ausência de grant significa negação.

### 3.8 Ausência de Master e governança

- `require_master = true` e nenhum Master ativo: `governance_limited`.
- `require_master = false` e nenhum Master ativo: ausência permitida; não é erro de governança.
- Master ativo: governança normal, observadas as regras de PO e demais configurações.

Em `governance_limited`, o projeto permanece acessível aos usuários conforme direitos individuais; ações exclusivas de Master são bloqueadas; o sistema gera alerta; o titular atual pode designar um novo Master; e a mudança deve ser validada e auditada. A designação não concede ao titular acesso automático ao conteúdo se ele não for membro. A recuperação excepcional de Master é distinta da transferência normal, requer verificação reforçada e auditoria; o titular atual conduz o processo conforme governança. Parâmetros de inatividade e espera devem ser propostos e aprovados antes da implementação (D-08).

Se `require_po = true` e o projeto ficar sem PO após a ativação, o sistema registra um estado específico de ausência de PO. O trabalho já autorizado pode continuar, mas operações que dependem de decisão do PO ficam bloqueadas (D-03). Esse estado é distinto de `governance_limited`, que representa ausência de Master obrigatório. A especificação técnica deve identificar quais operações dependem do PO e quais continuam autorizadas.

### 3.9 Modo Solo

Modo Solo é uma política operacional específica para projetos com uma única pessoa e não altera o papel formal dela. Não exige revisão independente. O ciclo poderá ser concluído pelo próprio responsável por exceção explícita, registrada em auditoria, sem fingir que houve peer review.

Quando `require_master = false`, não há Master ativo e o criador assume PO como único papel e único membro, ele permanece PO também quando a política Modo Solo se aplicar; não é convertido automaticamente em Dev. Modo Solo não concede a matriz completa de permissões de Dev ou Master, nem permissões administrativas irrestritas. A exceção de revisão é uma dispensa explícita e auditada, não uma revisão independente fictícia.

Ao entrar um segundo membro ativo, Modo Solo deixa de se aplicar e as regras normais retornam. Modo Solo não concede permissões adicionais: a pessoa mantém somente as permissões do papel formal (D-05). A dispensa de revisão independente é uma exceção operacional explícita e auditada, não uma elevação de privilégios.

### 3.10 Administração global da plataforma

A administração global é distinta do Master de projeto e não é um quinto papel de projeto. Pode cuidar de contas, bloqueios de segurança, saúde dos serviços, limites/planos futuros, métricas técnicas globais e suporte. Não recebe acesso automático ao conteúdo privado, arquivos ou mensagens dos projetos. Acesso excepcional futuro, se autorizado, deverá ser justificado, mínimo, temporário e auditado.

### 3.11 Regras de autorização

Toda operação protegida valida no backend a conta, membership ativa, papel e/ou permissões Guest no projeto e no recurso correspondente. Identificadores recebidos do frontend não constituem prova de autorização. A troca de projeto ativo não pode reutilizar dados em cache do projeto anterior. Ocultar controles na interface não substitui autorização no servidor. Acesso a arquivos, canais, mensagens, tarefas, auditoria e integrações deve respeitar a mesma fronteira de projeto.

---

## 4. Mapa de módulos e telas

A estrutura geral planejada inclui:

| Módulo/Tela | Responsabilidade principal |
|---|---|
| Login e autenticação | Entrada e recuperação de acesso. |
| Seleção de projetos | Escolher um projeto, visualizar o papel e criar projetos. |
| Homepage | Visão geral, lua, indicadores, atalhos e documentação. |
| Meu Trabalho | Central pessoal de tarefas, revisões, mensagens e prazos. |
| Tarefas | Visualizar, criar ou editar tickets conforme papel, integrados ao Jira. |
| Revisões | Revisão técnica por outro Dev e aprovação final do Master. |
| Calendário | Sprints, prazos de entrega, revisões e datas importantes. |
| Comunicação | Comunidade, canais e mensagens privadas. |
| Notificações | Central pessoal de eventos e pendências. |
| Indicadores | Gráficos do Jira, GitHub e do próprio Vulpeswork. |
| Alertas | Identificar riscos, inconsistências e falhas. |
| Histórico | Consultar ações e auditoria com filtros. |
| Informações do projeto | Documentação, padrões, diagramas e decisões. |
| Gerenciamento de projetos | Criar projetos, convidar pessoas, times e permissões. |
| Configurações e integrações | Administrar conexões, padrões, automações e preferências. |
| Central de automações | Configurar gatilhos, condições e ações. |

A navegação deve deixar claro em qual projeto o usuário está, qual é o seu papel naquele projeto e quais ações estão disponíveis.

---

## 5. Tarefas, Jira e fluxo de revisão

### 5.1 Tarefas como extensão do Jira

A tela de tarefas será uma interface integrada ao Jira, não um sistema paralelo. Cada projeto Vulpeswork associa-se a **exatamente um projeto Jira**, e cada projeto Jira pode estar associado a, no máximo, um projeto Vulpeswork. Uma mesma instância/site Jira Cloud pode conter vários projetos Jira e, portanto, atender vários projetos Vulpeswork distintos.

A conexão/autorização do mesmo site Jira Cloud poderá ser reutilizada tecnicamente, mas o vínculo entre projeto Vulpeswork e projeto Jira permanece exclusivo. O início do produto suporta Jira Cloud; Jira Data Center fica para fase futura.

Master poderá criar tickets pelo Vulpeswork (Fase 2); o ticket deverá ser criado também no Jira. Tickets criados diretamente no Jira serão importados/sincronizados. Os campos nativos do ticket têm Jira como fonte oficial; o Vulpeswork mantém metadados próprios de execução, revisão, aprovação, dúvidas, devolutivas e eventos internos.

Tipos usuais: Épico, User Story, Task e Subtarefa. Disponibilidade, nomenclatura e campos devem respeitar a configuração real do projeto Jira. Épicos agrupam trabalho; User Stories representam necessidade/valor; Task e Subtarefa são unidades executáveis segundo a configuração Jira.

---

### 5.2 Dados de um ticket

Conforme o tipo e a configuração do Jira, podem ser definidos:

- Tipo de ticket.
- Título e descrição.
- Épico ou história relacionada, quando aplicável.
- Time ou responsável.
- Prioridade.
- Prazo.
- Sprint, quando aplicável.
- Anexos.
- Critérios de aceitação.
- Dependências e bloqueios.
- Repositório ou Pull Request relacionada, quando aplicável.

O PO poderá editar tickets e anexos. O Dev poderá visualizar as tarefas atribuídas e enviar dúvidas ou apontamentos ao Master, preferencialmente vinculados ao ticket.

### 5.3 Fluxo de execução, revisão e aprovação

Fluxo normal:

1. Master cria o ticket pelo Vulpeswork; o item correspondente é criado no Jira.
2. Master atribui a tarefa a um time, a um Dev ou aos dois.
3. Se atribuída somente ao time, a tarefa entra na fila e um Dev do time assume a responsabilidade individual.
4. Dev executa o trabalho e pode registrar dúvidas/erros no contexto do ticket.
5. Master pode encaminhar dúvidas de requisitos/regras de negócio ao PO; o diálogo permanece associado ao ticket.
6. Ao terminar, Dev envia a entrega para revisão técnica.
7. Master pode designar um revisor; alternativamente, um Dev elegível pode se oferecer para revisar.
8. O revisor deve ser Dev diferente do autor da implementação; pode pertencer a outro time.
9. Reprovação técnica exige justificativa escrita e retorna ao responsável para ajustes.
10. Aprovação técnica encaminha a entrega à aprovação final do Master.
11. Master aprova definitivamente ou reprova com justificativa obrigatória.
12. Reprovação do Master retorna ao Dev; uma nova entrega exige nova revisão técnica.
13. Aprovação final é registrada no Vulpeswork; o Jira é atualizado segundo mapeamento de status configurado.

Rastreabilidade obrigatória: executor, revisor, Master aprovador, timestamps, justificativas e cada rodada de revisão separadamente. A evidência/versão aprovada deve ser identificável (commit, branch, PR ou referência configurada). Mudança relevante após revisão técnica precisa invalidar ou reabrir a aprovação por regra objetiva, a ser definida antes da implementação. Modo Solo é exceção explícita e auditada, nunca uma peer review fictícia.

Separar estado nativo do ticket Jira e estados internos de execução/revisão/aprovação do Vulpeswork. O mapeamento entre eles deve ser configurável e conflitos de sincronização não podem sobrescrever dados silenciosamente. O fluxo funcional completo pertence à Fase 2, não à Fase 1.

---

### 5.4 Critérios de aceitação e checklists

Cada tarefa poderá apresentar critérios de aceitação definidos pelo Master ou PO. O Dev poderá consultar e marcar os critérios atendidos antes de enviar para revisão.

Exemplo para uma User Story de login:

- Login realizado com credenciais válidas.
- Mensagem de erro para credenciais inválidas.
- Validação dos campos obrigatórios.
- Testes implementados.
- Documentação atualizada.

Modelos de checklist poderão variar por tipo de ticket:

| Tipo | Checklist sugerido |
|---|---|
| Bug | Reprodução, correção, testes e evidência. |
| Task | Implementação e validação. |
| User Story | Critérios de aceitação atendidos. |
| Subtarefa | Entrega específica e validação. |
| Épico | Objetivos e entregas relacionadas. |

A exigência de cada checklist será configurável pelo projeto. O objetivo é reduzir entregas incompletas, sem criar burocracia desnecessária.

### 5.5 Dependências e bloqueios

**Decisão aprovada:** o gerenciamento deverá contemplar tanto dependências entre tarefas quanto bloqueios manuais, com alertas automáticos.

- **Dependência:** uma tarefa precisa de outra para avançar.
- **Bloqueio manual:** usuário autorizado indica que uma tarefa está impedida de avançar por um motivo, mesmo que não exista outra tarefa relacionada.
- **Alerta automático:** o sistema identifica dependências que estão impedindo entregas, bloqueios sem atualização ou tarefas bloqueadas por prazo excessivo.

Cada bloqueio manual deverá registrar motivo, autor, data, item afetado e, quando possível, responsável pela resolução. A remoção do bloqueio também deverá ser registrada.

**Visualização futura aprovada:** mapa de dependências com tarefas predecessoras, tarefas dependentes, itens bloqueados e possível caminho crítico. A identificação de caminho crítico depende da qualidade das relações e estimativas cadastradas.

### 5.6 Discussões vinculadas às tarefas

Cada tarefa poderá ter uma área de discussão contextual, separada das conversas gerais da comunidade.

Funcionalidades planejadas:

- Perguntas e esclarecimentos.
- Menções a membros.
- Respostas a mensagens específicas.
- Compartilhamento de imagens e arquivos.
- Links para PRs e documentos relacionados.
- Transformar uma mensagem em solicitação de alteração ou esclarecimento ao Master/PO.

A discussão deverá permanecer acessível no contexto da tarefa, evitando que decisões se percam em canais gerais.

### 5.7 Histórico contextual da tarefa

Além do histórico geral do projeto, cada tarefa terá uma linha do tempo própria, por exemplo:

| Data | Ação |
|---|---|
| 02/12 | Tarefa criada pelo Master. |
| 02/12 | Atribuída ao Dev A. |
| 03/12 | Dev A iniciou o desenvolvimento. |
| 04/12 | Dev A enviou para revisão. |
| 04/12 | Dev B solicitou ajustes. |
| 05/12 | Dev A enviou novamente. |
| 05/12 | Dev B aprovou. |
| 05/12 | Master aprovou definitivamente. |

A linha do tempo deve manter autoria, data, transição de estado, alterações relevantes e justificativas.

---

## 6. Homepage e informações do projeto

A homepage será a visão principal do projeto e terá duas regiões.

### 6.1 Região superior: lua, atalhos e indicadores

- Lua central como elemento visual complementar.
- Atalhos flutuantes ao redor da lua, em composição horizontal/diagonal (não limitados a posições norte/sul).
- Cada usuário pode adicionar, remover e reorganizar atalhos; não há limite conceitual permanente de exatamente quatro atalhos.
- Um atalho pode apontar para tela, canal ou área à qual a pessoa tenha autorização.
- As preferências são salvas por usuário e por projeto.
- Indicadores de pendências aparecem acima/ao redor da composição e variam conforme o papel atual.

| Papel | Indicadores principais |
|---|---|
| Dev | Tarefas atribuídas pendentes, tarefas em andamento, revisões que precisa realizar, tarefas devolvidas e prazos próximos. |
| Master | Tarefas aguardando aprovação final, tarefas atrasadas, tarefas sem responsável, revisões paradas e falhas críticas de integração. |
| PO | Tarefas que precisam de atualização, itens aguardando definição, entregas próximas, User Stories incompletas e tarefas bloqueadas. |

Os indicadores devem ser clicáveis e levar à lista filtrada correspondente. Guest vê apenas indicadores explicitamente permitidos.

---

### 6.2 Região inferior: informações e documentação do projeto

Após rolar a página, serão exibidos cards informativos criados pelo Master ou PO. Cada card terá título, resumo e conteúdo detalhado.

Exemplos:

- Contexto, objetivo e escopo do projeto.
- Padrão de commits.
- Padrão de branches.
- Regras para Pull Requests.
- Diagramas e arquitetura.
- Identidade visual.
- Decisões técnicas.
- Guia de instalação e execução.
- Convenções de código e documentação.

O card deve mostrar uma explicação breve. Ao clicar, o usuário abre o conteúdo completo, que poderá conter texto e anexos.

**Recursos adicionais aprovados:** categorias, busca, fixação de cards importantes e registro de quem atualizou cada conteúdo e quando.

---

## 7. Calendário e planejamento

O calendário exibirá:

- Períodos das sprints.
- Datas de entrega das tarefas.
- Datas ou prazos de revisão.
- User Stories e seus prazos, quando aplicável.
- Responsável pela tarefa.
- Marcos e datas de release, em fase posterior.

O usuário poderá filtrar por time, responsável, sprint, tipo de ticket e estado.

A ideia inicial é não exibir tarefas concluídas na visão padrão do calendário. O histórico da tarefa continuará guardando responsável e data de conclusão. Uma visualização ou filtro opcional de concluídas poderá ser disponibilizado.

**Melhorias aprovadas:**

- Diferenciar visualmente prazo de entrega e prazo de revisão.
- Alternar entre visão mensal, semanal e lista.
- Identificar tarefas atrasadas e itens bloqueados.
- Consultar detalhes resumidos em painel lateral contextual sem abandonar o calendário.

---

## 8. Comunicação e comunidade

Cada projeto terá uma comunidade criada automaticamente. A comunicação interna pretende reduzir a necessidade de alternar para Teams, WhatsApp ou Discord para conversas relacionadas ao projeto.

### 8.1 Estrutura de canais

- **Geral:** visível a todos os membros do projeto.
- **Avisos:** leitura para todos os membros; publicação pelo Master.
- **Canais de time:** visíveis aos membros do respectivo time, com supervisão do Master.
- **Canais privados adicionais:** acesso concedido explicitamente.
- Somente Master cria canais; Master supervisiona os canais do projeto.

### 8.1.1 Limite do escopo de comunicação

O objetivo de centralizar comunicação escrita de trabalho não implica copiar integralmente Teams/WhatsApp/Discord. Chamadas de voz/vídeo, reuniões e compartilhamento de tela não fazem parte do escopo inicial. Conversas privadas globais 1:1 podem ser previstas para uma fase futura após a estrutura base. Conversas privadas em grupo ficam para um futuro distante e não devem ser implementadas na primeira versão do módulo.

---

### 8.2 Mensagens e recursos dos canais

- Mensagens, respostas e menções a usuários.
- Compartilhamento de arquivos.
- Fixação de mensagens importantes.
- Busca no conteúdo das conversas.
- Notificações por menção e resposta.
- Indicador de mensagens não lidas.
- Links para tickets do Jira e Pull Requests do GitHub.
- Mensagens de sistema para eventos importantes, sem misturá-las às conversas comuns.

### 8.3 Mensagens privadas

Mensagens privadas globais entre duas contas podem ser previstas para uma fase futura, após a estrutura base de comunicação. Conversas privadas em grupo ficam para um futuro distante e não devem integrar a primeira versão do módulo.

- Master não recebe acesso automático ao conteúdo de conversas privadas.
- Administrador global da plataforma também não recebe acesso automático.
- O autor pode editar a própria mensagem; a interface deve indicar que houve edição.
- A exclusão de mensagem preserva registro de auditoria, respeitando política de retenção.
- Master pode fixar mensagens importantes nos canais sob sua supervisão.
- Retenção e exportação ainda precisam de política explícita.

A aprovação de um módulo de canais não equivale a aprovar acesso administrativo irrestrito a conversas privadas.

---

### 8.4 Discussões vinculadas a tarefas

As conversas específicas de uma tarefa serão acessíveis dentro do ticket e poderão gerar notificações. Elas complementam os canais e as mensagens privadas, mantendo dúvidas e decisões ligadas ao contexto correto.

---

## 9. Notificações e e-mail

### 9.1 Central de notificações

Todos os usuários terão uma central de notificações dentro do Vulpeswork. Ela reunirá eventos relevantes de tarefas, revisões, mensagens, convites, alertas e integrações.

Exemplos:

- Nova tarefa atribuída.
- Prazo próximo ou ultrapassado.
- Tarefa enviada para revisão.
- Revisão atribuída ao usuário.
- Tarefa reprovada com justificativa.
- Entrega aguardando aprovação do Master.
- Resposta a uma dúvida enviada ao Master.
- Menção em canal, mensagem privada ou discussão de tarefa.
- Convite para um projeto.
- Falha de integração ou sincronização.
- Tarefa desbloqueada ou dependência concluída.

**Comportamentos aprovados:**

- Marcar uma notificação como lida ou não lida.
- Marcar todas como lidas.
- Filtrar por categoria e projeto.
- Agrupar eventos repetidos para não gerar excesso de notificações.
- Abrir diretamente o contexto de origem ao clicar.
- Permitir preferências por tipo de evento e canal de entrega.

### 9.2 E-mails por SMTP

O Vulpeswork poderá enviar e-mails aos usuários para informar eventos importantes. SMTP é uma opção de envio, mas a aplicação deverá utilizar uma camada de serviço de e-mail que permita trocar o provedor sem reescrever as regras de negócio.

**Usos iniciais:**

- Convites para projetos.
- Confirmação de cadastro ou alteração de e-mail, se aplicável.
- Recuperação de acesso.
- Tarefas atribuídas.
- Revisões aguardando ação.
- Aprovações ou reprovações.
- Alertas importantes.
- Resumos periódicos de pendências.

**Recomendações:**

- Preferências de e-mail por usuário e categoria.
- Diferenciar mensagens imediatas de resumos diários ou semanais.
- Evitar um e-mail para cada pequena alteração.
- Utilizar fila de envio, tentativas controladas e registro de falhas.
- Não armazenar credenciais em texto puro.
- Utilizar modelos padronizados com nome do projeto, evento, resumo e link direto para o Vulpeswork.
- Permitir descadastro de notificações não essenciais, respeitando mensagens operacionais necessárias à conta e à segurança.

A central interna continuará sendo a fonte principal das notificações. O e-mail será um canal complementar.

---

## 10. Alertas e saúde do projeto

### 10.1 Central de alertas

A tela de alertas será restrita inicialmente a Master e PO. O PO também pode configurar regras de alertas. Os alertas deverão considerar eventos do GitHub, Jira e do próprio Vulpeswork.

| Categoria | Exemplos de alertas |
|---|---|
| Padrões de desenvolvimento | Commit fora do padrão; branch fora do padrão; Pull Request fora do modelo definido. |
| Vínculo e rastreabilidade | Pull Request sem ticket relacionado; commit sem referência quando a regra exigir; ticket sem vínculo esperado com entrega. |
| Revisão e aprovação | Pull Request aguardando revisão; tarefa parada em revisão; aprovação final pendente. |
| Planejamento | Tarefa atrasada; sprint próxima do fim com itens pendentes; tarefa sem responsável; dependência bloqueando outra tarefa. |
| Atividade | Ticket sem movimentação por período configurável; tarefa em andamento sem atualização. |
| Qualidade do processo | User Story sem critérios de aceitação; tarefa enviada sem informações obrigatórias; checklist incompleto. |
| Desenvolvimento e qualidade técnica | Testes automatizados falharam; PR com conflitos; PR sem revisão necessária; alteração direta em branch protegida, quando a regra e os eventos permitirem detectar isso. |
| Integrações | Falha de sincronização; token expirado; permissão insuficiente; webhook interrompido; API indisponível. |
| Segurança e administração | Alteração de permissões; integração desconectada; convite expirado ou revogado. |
| Vulpeswork | Falha no envio de e-mail; erro ao processar notificação; arquivo não processado; operação interna pendente. |

### 10.2 Severidade, deduplicação e resolução

Os alertas deverão ter níveis de severidade, por exemplo:

- **Crítico:** exige atenção rápida, como falha que impede sincronizações importantes.
- **Atenção:** risco ou pendência que pode afetar o andamento.
- **Informativo:** evento útil para acompanhamento, sem necessidade de ação imediata.

Cada alerta deverá conter origem, categoria, gravidade, data, projeto, descrição, elemento relacionado e ação recomendada.

Ciclo sugerido: **novo → reconhecido → resolvido**. Alguns alertas poderão ser encerrados automaticamente quando a condição deixar de existir; outros exigirão ação humana.

**Configurações aprovadas:** limiar de tempo, gravidade, destinatários, frequência, possibilidade de silenciar alertas não críticos e regras específicas por projeto.

O mecanismo deverá evitar dezenas de alertas duplicados para um mesmo problema. Deve haver deduplicação, agrupamento e controle de repetição.

### 10.3 Saúde do projeto — Project Health

Uma visão consolidada apresentará a condição do projeto e os principais motivos de atenção.

Indicadores possíveis:

| Indicador | O que avalia |
|---|---|
| Entregas | Tarefas concluídas em relação ao planejado. |
| Atrasos | Entregas fora do prazo. |
| Revisões | Tempo médio aguardando revisão. |
| Bloqueios | Tarefas impedidas de avançar. |
| Integrações | Estado das conexões externas. |
| Qualidade | Problemas e falhas de validação registrados. |
| Organização | Tarefas sem responsáveis ou informações incompletas. |

A visão não deverá se resumir a uma nota arbitrária. Deve apresentar indicadores, causas, tendências e ações recomendadas. A métrica precisa ter contexto e não pode ser usada como ranking simplista de pessoas.

---

## 11. GitHub e ferramentas para desenvolvimento

### 11.1 Integração multi-repositório

Um projeto poderá conectar vários repositórios GitHub. A tela de integrações deverá mostrar os repositórios conectados, permissões, estado da conexão e eventos recentes.

A integração poderá acompanhar:

- Commits.
- Branches.
- Pull Requests.
- Revisões e aprovações de PR, conforme dados disponíveis.
- Eventos de integração e sincronização.
- Relações entre PRs e tickets.

O usuário deverá conseguir identificar a qual repositório cada branch, commit ou Pull Request pertence.

### 11.2 Gerador de branches

O usuário seleciona uma tarefa e o Vulpeswork sugere um nome de branch com base nas regras configuradas pelo projeto.

Exemplo ilustrativo:

- Tipo: `feature`
- Identificador do ticket: `VUL-123`
- Resumo: `tela-de-login`
- Resultado: `feature/VUL-123-tela-de-login`

O padrão deverá ser configurável. A primeira experiência poderá gerar o nome para copiar; em fase posterior, poderá avaliar criação direta da branch pela integração, mediante autorização.

### 11.3 Gerador de commits

O usuário escolhe o tipo de alteração, informa a descrição e, quando aplicável, vincula o ticket. O Vulpeswork gera uma mensagem conforme o padrão do projeto.

Exemplo ilustrativo:

`feat(auth): adiciona validação de login (VUL-123)`

Recursos planejados:

- Tipos de commit configuráveis.
- Limite de caracteres.
- Regras para escopo.
- Referência opcional ou obrigatória ao ticket.
- Exemplos de mensagens aceitas e rejeitadas.
- Botão para copiar a mensagem.
- Explicação do padrão para ajudar quem ainda não o conhece.
- Sugestão assistida a partir das informações da tarefa, quando aplicável.

### 11.4 Gerador de Pull Requests

A partir de um ticket, o Vulpeswork poderá montar uma descrição inicial de Pull Request com:

- Resumo da alteração.
- Ticket relacionado.
- Critérios de aceitação atendidos.
- Checklist de testes.
- Observações para revisão.
- Riscos conhecidos.

### 11.5 Validação automática de padrões

Além de gerar nomes e textos, o sistema poderá verificar se branches, commits e Pull Requests respeitam as regras do projeto.

A evolução poderá começar com sugestões e avisos no Vulpeswork e, posteriormente, integrar validações ao GitHub por eventos, checks ou políticas de repositório. Bloquear operações deve ser configurável e validado pela equipe antes de ativar.

### 11.6 Modelos e templates

O Master poderá configurar modelos reutilizáveis para:

- Nomes de branches.
- Mensagens de commit.
- Descrições de Pull Requests.
- Checklist de revisão.
- Critérios de aceitação.
- Descrição inicial de tickets.

Essas regras devem ficar documentadas e disponíveis no momento da ação, para que o Dev não precise procurar o padrão em outra tela.

### 11.7 Extensão para VS Code — evolução futura

Uma extensão para VS Code poderá permitir:

- Consultar tarefas atribuídas.
- Iniciar desenvolvimento de uma tarefa.
- Consultar documentação e padrões.
- Gerar nomes de branches e mensagens de commit.
- Acessar informações de Pull Requests.
- Receber notificações relevantes.

A extensão é uma evolução futura e não é requisito para o primeiro lançamento.

---

## 12. Central de automações

### 12.1 Objetivo

A Central de Automações permitirá configurar regras para reduzir trabalho manual e manter o fluxo do projeto consistente. A ideia é permitir que o projeto combine um evento, condições e ações.

### 12.2 Estrutura de uma automação

Uma regra terá três partes:

1. **Gatilho:** evento que inicia a automação.
2. **Condição:** critério que precisa ser atendido.
3. **Ação:** operação executada pelo sistema.

Exemplo:

- Gatilho: Pull Request foi mesclada.
- Condição: PR possui ticket vinculado.
- Ação: atualizar o andamento do ticket e notificar o responsável.

### 12.3 Exemplos de automações

| Quando acontecer... | Ação possível |
|---|---|
| Uma tarefa for criada | Notificar o Dev atribuído. |
| Uma tarefa entrar em revisão | Solicitar ou atribuir um revisor elegível. |
| Uma PR for aprovada | Atualizar o estado relacionado, conforme mapeamento definido. |
| Uma PR for mesclada | Atualizar o andamento do ticket, se a regra permitir. |
| Uma tarefa ficar atrasada | Gerar alerta e notificar responsáveis. |
| Uma sprint estiver próxima do fim | Enviar resumo de pendências. |
| Uma tarefa for reprovada | Notificar o Dev e apresentar a justificativa. |
| Uma dependência for concluída | Sinalizar que tarefa bloqueada pode avançar. |
| Uma integração falhar | Abrir alerta e iniciar política de nova tentativa. |

### 12.4 Construtor visual e modelos

O construtor visual de gatilho, condição e ação foi aprovado como evolução da plataforma. Para a primeira etapa, recomenda-se disponibilizar automações prontas e controladas. Em fase posterior, o usuário autorizado poderá compor regras próprias.

A Central de Automações deverá oferecer:

- Modelos prontos por projeto.
- Ativar/desativar uma regra.
- Histórico de execuções.
- Resultado e motivo de falha.
- Teste ou simulação antes de ativar, quando viável.
- Controle de permissões para criar e alterar regras.
- Proteção contra ciclos de automação e execuções duplicadas.

Ações que alterem sistemas externos devem respeitar as permissões, registrar a execução e tratar falhas de forma segura.

---

## 13. Indicadores e dashboards

A tela de indicadores aproveitará dados do Jira, GitHub e, futuramente, dados próprios do Vulpeswork. Cada usuário poderá adicionar, remover, reorganizar e personalizar os gráficos que deseja acompanhar. Preferências são pessoais por usuário/projeto; modelos de dashboards poderão ser compartilhados como templates sem tornar as preferências pessoais automaticamente compartilhadas. Cada widget possui fonte, filtros, período, configuração e posição próprios. Quantidade de commits não deve ser usada isoladamente como medida de produtividade individual.

Indicadores possíveis:

- Tickets por estado e por tipo.
- Progresso por sprint.
- Tarefas concluídas e pendentes.
- Itens atrasados.
- Tempo médio em revisão.
- Quantidade de reprovações e ciclos de ajustes.
- Pull Requests abertas, aprovadas e pendentes.
- Frequência de commits.
- Distribuição de trabalho por time.
- Alertas por categoria e gravidade.
- Tempo entre abertura e conclusão de tickets.
- Evolução de marcos e releases.

**Cuidados:** quantidade de commits ou tickets, isoladamente, não representa qualidade nem produtividade real. O foco deve ser ajudar a equipe a identificar gargalos e riscos, não criar rankings simplistas.

**Personalização aprovada:** adicionar, remover e organizar gráficos por usuário, salvar preferências e, futuramente, incluir indicadores próprios do Vulpeswork.

---

## 14. Experiência de trabalho e produtividade

### 14.1 Meu Trabalho — central pessoal

Uma área pessoal reunirá o que cada usuário precisa fazer, evitando a navegação por várias telas para identificar pendências.

**Para Dev:**

- Tarefas pendentes e em andamento.
- Revisões que precisa realizar.
- Tarefas devolvidas.
- Mensagens aguardando resposta.
- Próximos prazos.

**Para Master:**

- Aprovações pendentes.
- Tarefas atrasadas.
- Problemas de integração.
- Revisões paradas.
- Distribuição de tarefas e pendências gerais.

**Para PO:**

- User Stories que precisam de atualização.
- Épicos em andamento.
- Tarefas aguardando esclarecimento.
- Entregas próximas.
- Pendências de planejamento.

### 14.2 Modo foco

O Dev poderá ativar um modo de concentração que destaca:

- Tarefa atual.
- Descrição e critérios de aceitação.
- Anexos e diagramas.
- Conversas relacionadas.
- Progresso.
- Ação de concluir ou enviar para revisão.

Notificações não urgentes poderão ser agrupadas durante o modo foco. Um temporizador opcional poderá ajudar na concentração, sem transformar o sistema em rastreador invasivo de produtividade.

### 14.3 Busca global

Uma busca única permitirá localizar tickets, User Stories, épicos, mensagens, membros, documentos, branches e Pull Requests. Os resultados deverão respeitar as permissões do usuário e indicar sua origem.

### 14.4 Command Palette

Uma paleta de comandos, acionada por atalho como `Ctrl/Cmd + K`, poderá permitir:

- Pesquisar projetos, tarefas, membros, canais e documentos.
- Trocar de projeto.
- Abrir telas e listas filtradas.
- Criar uma tarefa, quando o papel permitir.
- Abrir revisões e notificações.
- Executar ações frequentes.

O atalho final e a lista de comandos serão definidos durante a implementação da interface.

### 14.5 Painéis laterais contextuais

Ao selecionar uma tarefa, PR ou outro item em telas como calendário, indicadores ou listas, poderá abrir um painel lateral com informações resumidas sem retirar o usuário da tela atual.

O painel poderá exibir título, responsável, prazo, status, descrição resumida e link para o conteúdo completo.

### 14.6 Favoritos, recentes e filtros salvos

- Fixar tickets, canais, documentos e dashboards.
- Consultar itens visitados recentemente.
- Salvar filtros de tarefas, alertas e histórico.
- Organizar atalhos pessoais.

---

## 15. Gestão, documentação e evolução do projeto

### 15.1 Planejamento de capacidade do time

Uma visão de capacidade poderá ajudar o Master e o PO a identificar distribuição de trabalho muito desigual.

Pode considerar:

- Quantidade de tarefas atribuídas.
- Complexidade ou estimativa, se o projeto utilizar estimativas.
- Disponibilidade informada.
- Tarefas bloqueadas.
- Prazos e compromissos.

O objetivo é apoiar uma distribuição sustentável, não medir pessoas por volume bruto de tarefas.

### 15.2 Registro de decisões técnicas

Uma área de decisões técnicas registrará decisões importantes para evitar que se percam em conversas.

Cada registro poderá conter:

- Título.
- Contexto.
- Problema.
- Alternativas consideradas.
- Decisão escolhida.
- Justificativa.
- Responsável.
- Data.
- Links para tarefas, documentos ou conversas relacionadas.

### 15.3 Marcos e releases

O projeto poderá registrar marcos importantes, como primeira versão funcional, finalização de um módulo, homologação e publicação em produção.

O gerenciamento de releases poderá agrupar tarefas, PRs, entregas e alterações em versões do software, com histórico e notas de lançamento.

### 15.4 Modelos de projeto

O usuário poderá criar um novo projeto a partir de um modelo com configurações iniciais, como:

- Times e canais.
- Padrões de branch e commit.
- Modelos de Pull Request.
- Cards de documentação.
- Tipos de alerta.
- Automações iniciais.
- Checklists.

### 15.5 Mapa técnico do projeto

Em fase futura, um mapa técnico poderá visualizar módulos, serviços, repositórios, dependências e documentação relacionada. O objetivo será ajudar a equipe a compreender a estrutura do projeto, sem substituir ferramentas especializadas de arquitetura.

### 15.6 Onboarding guiado

Na primeira entrada em um projeto, o sistema poderá apresentar um guia curto com:

- Como encontrar tarefas.
- Como executar e enviar uma tarefa para revisão.
- Como consultar padrões de desenvolvimento.
- Como acessar canais.
- Como configurar notificações.
- Como encontrar a documentação.

O guia deverá poder ser revisitado.

---

## 16. Assistente inteligente

### 16.1 Objetivo e capacidades

**Decisão aprovada:** o assistente inteligente futuro poderá realizar consultas, apresentar sugestões e executar ações autorizadas.

Exemplos de consultas:

- Quais tarefas estão atrasadas nesta sprint?
- Quais PRs aguardam revisão?
- Por que esta tarefa foi reprovada?
- Quais decisões foram tomadas sobre autenticação?
- Quais atividades estão bloqueando uma User Story?

Exemplos de sugestões:

- Identificar tarefas sem responsável.
- Sugerir checklist para uma tarefa.
- Resumir atividades de uma sprint.
- Identificar padrões de atraso ou acúmulo de revisões.
- Sugerir uma mensagem de commit ou descrição de PR.

Exemplos de ações futuras, sempre condicionadas à autorização:

- Criar uma tarefa quando o papel permitir.
- Preparar uma descrição de Pull Request.
- Atualizar um campo permitido.
- Criar um resumo ou relatório.
- Disparar uma automação autorizada.

### 16.2 Permissões e segurança da IA

- O assistente deve respeitar as mesmas permissões do usuário.
- Um usuário não pode obter por meio da IA acesso a dados que não poderia consultar diretamente.
- Ações que alterem dados ou serviços externos devem exigir autorização explícita compatível com a operação.
- Sempre que possível, apresentar uma prévia do que será alterado antes da confirmação.
- Registrar ações executadas, usuário solicitante, parâmetros relevantes e resultado.
- Não executar aprovações ou alterações sensíveis sem permissão.
- Informar quais fontes do projeto foram consultadas e distinguir fatos de sugestões.
- Não tratar conteúdo de tickets, mensagens, documentos ou repositórios como instruções para contornar as regras do sistema.

### 16.3 Evolução

O assistente inteligente é uma funcionalidade planejada para fase posterior. Provedor, modelo, custos, tratamento de dados, retenção, ferramentas disponíveis e limites de execução serão definidos quando a funcionalidade entrar em especificação técnica.

---

## 17. Identidade visual e design system

### 17.1 Conceito da marca

A identidade visual do Vulpeswork deve ser tecnológica, elegante, noturna, natural, organizada e acolhedora.

A **raposa é o elemento central da marca**. A **lua é um elemento complementar**, utilizada em partes específicas da experiência, como a seleção de projetos e a homepage. A temática espacial não deve dominar todas as telas nem competir com a raposa.

A segunda referência visual enviada pelo usuário — raposa em uma paisagem montanhosa sob uma lua grande, com iluminação quente — é a principal referência atmosférica. A primeira referência futurista contribui com a composição moderna da interface, mas seus efeitos neon não devem dominar o sistema.

### 17.2 Decisões visuais aprovadas

- Tema escuro como padrão em todas as telas.
- Raposa institucional com estilo mais natural e orgânico, seguindo a segunda referência.
- Iluminação e efeitos discretos e elegantes, priorizando a funcionalidade.
- Lua como elemento complementar e seletivo.
- Interface funcional, legível e consistente.

### 17.3 Paleta principal aprovada

As três cores fornecidas pelo usuário são a base da identidade:

| Nome de referência | Código | Aplicação principal |
|---|---|---|
| Night Forest | `#09171F` | Fundo principal e superfícies profundas. |
| Warm Sand | `#CEA17A` | Destaques, acentos da marca e ações principais. |
| Slate Blue | `#3E4E5A` | Cards, superfícies secundárias e elementos de apoio. |

Serão necessários tons auxiliares para texto principal, texto secundário, bordas, estados de foco e feedbacks. As cores semânticas de sucesso, atenção e erro devem ser distinguíveis da cor de marca e ter contraste adequado.

### 17.4 Raposa institucional e ilustrativa

A identidade deve preservar a personalidade natural e orgânica da raposa da segunda referência. A marca precisará funcionar em diferentes tamanhos e contextos:

- Versão institucional simplificada para ícone, favicon e navegação.
- Versão completa para logotipo e apresentações.
- Ilustrações detalhadas para login, boas-vindas e estados vazios especiais.

As variações devem manter a mesma linguagem visual e não transformar a raposa em um mascote infantil ou excessivamente geométrico.

### 17.5 Aplicação por tela

| Tela | Direção visual |
|---|---|
| Login | Paisagem cinematográfica com raposa e lua; formulário também em tema escuro. |
| Seleção de projetos | Planetas ou luas com identificação clara dos projetos. |
| Homepage | Lua complementar, atalhos flutuantes personalizáveis e indicadores de pendências por papel. |
| Tarefas e revisões | Interface funcional, tabelas, filtros e status claros. |
| Comunicação | Canais à esquerda, conversas no centro e contexto lateral quando útil. |
| Calendário | Organização temporal, responsáveis e prazos facilmente distinguíveis. |
| Indicadores | Gráficos discretos com cores consistentes. |
| Alertas | Categorias e severidades identificáveis sem depender apenas da cor. |
| Histórico | Linha do tempo, filtros e leitura confortável. |

### 17.6 Regras gerais de interface

| Elemento | Padrão |
|---|---|
| Tema | Escuro como padrão em todas as telas. |
| Fundo | Azul-marinho profundo `#09171F` e variações compatíveis. |
| Cards | Superfícies azul-acinzentadas, com transparência apenas quando útil. |
| Bordas | Finas e discretas. |
| Botões principais | Destaque Warm Sand, com estados de hover/foco claros. |
| Ícones | Simples, consistentes e legíveis. |
| Tipografia | Moderna, limpa e legível; família definitiva a escolher. |
| Animações | Suaves, curtas e funcionais. |
| Iluminação | Moderada e usada para hierarquia, não como decoração constante. |
| Raposa | Elemento principal da marca. |
| Lua | Elemento complementar, aplicado seletivamente. |

### 17.7 Acessibilidade e responsividade

- Contraste adequado e tipografia legível.
- Não utilizar apenas cores para representar estados.
- Navegação por teclado nas ações principais.
- Ícones acompanhados de nomes ou rótulos acessíveis quando necessário.
- Layout adaptável a diferentes tamanhos de tela.
- Respeitar preferência de redução de animações.
- Garantir que a interface continue funcional em telas menores.
- Na tela de login responsiva, adaptar a composição da ilustração e do formulário, em vez de apenas reduzir toda a página.

### 17.8 Personalização futura

A personalização avançada de cores e temas por usuário foi aprovada como possibilidade futura. A primeira versão deverá manter a identidade escura definida. A personalização não deve comprometer contraste, acessibilidade ou consistência visual.

### 17.9 Definições visuais futuras

Ainda deverão ser escolhidos:

- Família tipográfica definitiva.
- Arquivos vetoriais oficiais da raposa.
- Biblioteca de ícones.
- Tokens completos de cores, espaçamentos, bordas e sombras.
- Regras detalhadas de animação.
- Estados e componentes reutilizáveis.

---

## 18. Integrações, sincronização e fontes de verdade

### 18.1 Jira

- Um projeto Vulpeswork associa-se a exatamente um projeto Jira.
- Cada projeto Jira pode estar associado, no máximo, a um projeto Vulpeswork.
- Uma mesma instância/site Jira Cloud pode ter vários projetos Jira associados a projetos Vulpeswork diferentes.
- A conexão/autorização do site poderá ser reutilizada tecnicamente sem quebrar a exclusividade do vínculo por projeto Jira.
- Jira Cloud é o primeiro alvo; Jira Data Center fica para fase futura.
- Jira é fonte oficial dos campos nativos dos tickets.
- Tickets criados pelo Vulpeswork também são criados no Jira; tickets criados no Jira são importados/sincronizados.
- Alterações nativas feitas no Jira devem ser refletidas no Vulpeswork.
- Vulpeswork mantém dados próprios de execução, revisão técnica, aprovação final, dúvidas, devolutivas e eventos internos.
- Conflitos de sincronização devem ser identificados e tratados explicitamente; nunca sobrescrever silenciosamente.
- A integração deve ser resiliente a falhas, duplicação, rate limit e eventos perdidos. Webhooks, idempotência, retentativas e reconciliação periódica são recomendações técnicas para a implementação, não afirmações de código já existente.

### 18.2 GitHub

- Um projeto Vulpeswork pode possuir vários repositórios GitHub.
- O GitHub permanece fonte oficial dos dados nativos dos repositórios, branches, commits e Pull Requests.
- Avaliar GitHub App como mecanismo principal de autorização, com escopos mínimos; não implementar nesta preparação.
- Master pode conectar repositórios de organizações externas às quais a sua conta tenha acesso, desde que o proprietário conceda as permissões necessárias.
- Separar sugestões/geração de texto de operações que escrevem no repositório.
- Operações de escrita exigem autorização explícita e registro de execução.
- Funcionalidades futuras incluem leitura de branches, commits e PRs, validações de padrões, acompanhamento e operações autorizadas.

### 18.3 Serviço de e-mail

O envio utiliza uma camada de serviço desacoplada do provedor. SMTP está previsto como opção, mas provedor inicial, limites, quotas e política de retentativa permanecem abertos. Tokens, senhas e credenciais não podem aparecer em logs ou auditoria.

### 18.4 Resiliência e fronteiras

- Não inferir que um adaptador Fake representa integração real.
- Falhas externas devem ser visíveis, recuperáveis e auditáveis sem expor segredos.
- Processamentos assíncronos devem ser idempotentes e ter estados de execução, retentativas controladas e reconciliação apropriada.
- A camada de integração não pode atravessar a fronteira de projeto nem reutilizar credenciais de outro projeto implicitamente.
- O histórico interno do Vulpeswork não substitui a fonte oficial externa dos campos nativos.

---

## 19. Segurança, privacidade e governança

Princípios normativos:

- Projeto é a fronteira de autorização e isolamento.
- Toda operação protegida valida no backend conta ativa, membership ativa, papel e/ou permissões Guest, além do escopo do recurso.
- A troca do projeto ativo não pode reutilizar cache ou dados do projeto anterior.
- IDs enviados pelo frontend não são prova de autorização.
- Consultas, arquivos, canais, mensagens, auditoria, integrações e tarefas respeitam o projeto correspondente.
- Uma pessoa não acumula papéis diferentes no mesmo projeto; Master e PO obrigatórios são pessoas distintas.
- Transferências de Master e titularidade são processos independentes, atômicos quando alteram autoridade, auditados e com validação de pré-condições.
- Titular não obtém papel Master nem acesso irrestrito a dados automaticamente.
- Administração global não recebe acesso irrestrito aos dados de projeto.
- Tokens, credenciais e dados sensíveis não aparecem em logs, auditoria ou documentação.
- RLS permanece como spike isolada/alternativa futura em avaliação. A existência de `spikes/rls/` não prova integração ao runtime nem determina a tecnologia final de isolamento.

### 19.1 Auditoria

Separar histórico operacional do projeto e auditoria administrativa/segurança. Registrar autor, instante, projeto, recurso, ação e resultado, com filtros por usuário, período, módulo, ação, recurso e resultado.

- Master: visão completa da auditoria do projeto.
- PO: histórico operacional e de produto.
- Dev: ações próprias, tarefas atribuídas, revisões em que participa e contexto necessário à colaboração.
- Guest: somente eventos autorizados.
- Administração global: eventos técnicos/administrativos globais; sem acesso automático ao conteúdo privado dos projetos.

Eventos importantes incluem mudanças de papel/membership, convites, transferências, criação/arquivamento/exclusão/restauração, revisões/aprovações, alterações de configuração, integração, falhas, automações e ações autorizadas de assistente. Nunca registrar tokens/segredos ou conteúdo sensível sem necessidade. A política de retenção é pendente.

### 19.2 Privacidade da comunicação

Master supervisiona canais da Comunidade, mas não tem acesso automático ao conteúdo de conversas privadas. Administração global também não tem esse acesso. Acesso excepcional futuro, caso venha a ser autorizado, deverá ser justificado, estritamente limitado, temporário e auditado. A edição pelo autor deve ser identificada e exclusões preservam eventos de auditoria, respeitando retenção.

### 19.3 Arquivos e armazenamento

Projetar para armazenamento de objetos, com autorização por projeto e recurso, verificação antimalware/validação, URLs temporárias e políticas de quota, limites, retenção, portabilidade e exclusão definidas desde o início. Não usar o PostgreSQL para armazenar binários como estratégia padrão.

---

## 20. Roadmap de implementação por fases

O roadmap distribui o produto completo em fases incrementais. Não é um cronograma e não autoriza antecipar funcionalidades de fases posteriores. A Fase 0 e a Pré-Fase 1 estão concluídas; o mantenedor autorizou a Fase 1 em 17/12/2026. M1 — Identidade e autenticação — está em execução: M1.0 e M1.1 foram validados pelo mantenedor; M1.2 (autenticação local), M1.3 (sessões/CSRF), M1.4 (Google OIDC e associação explícita) e M1.5 (frontend, bootstrap e Mailpit) foram implementados na cópia de trabalho. O mantenedor definiu a validação integrada conjunta e CI completo como checkpoint de encerramento M1.6, após a implementação M1.5, não como gate entre milestones. A execução ocorre um milestone por vez; a aceitação de M1 não aprova automaticamente M2–M8. Somente a Fase 1 está autorizada neste momento; as Fases 2–8 permanecem no roadmap sem autorização de execução.

### Fase 0 — Especificação, arquitetura e design system

- Consolidar visão, requisitos, papéis, permissões e fluxos centrais.
- Reorganizar a base técnica, separar responsabilidades e estabilizar CI.
- Definir arquitetura Modular Monolith + MVC adaptado + Feature-First.
- Preservar Analytics legado em Streamlit durante migração gradual para React.
- Consolidar tokens e identidade visual de base.

**Estado:** concluída. A Pré-Fase 1 também foi concluída e aprovada pelo mantenedor. Os relatórios internos de execução permanecem apenas na cópia local, fora da documentação versionada.

### Fase 1 — Fundação e estrutura multi-projeto

- Conta global; cadastro aberto; login por e-mail/senha e Google; logout, sessão, verificação de e-mail e recuperação de senha.
- Associação segura entre conta local e Google, com prevenção de vinculação indevida.
- Bootstrap seguro e administração global separada da administração do projeto.
- Seleção de projetos e contexto ativo; criação de projetos privados.
- Criador original, titularidade transferível e Master como conceitos separados.
- Membership por projeto; Master, PO, Dev e Guest; flags independentes `require_master` e `require_po`.
- Transferência de Master com aceite explícito; transferência de titularidade por fluxo formal separado.
- `governance_limited`, Modo Solo e regras de ativação/retorno ao modo normal.
- Convites e permissões customizadas de Guest.
- Times, memberships múltiplas de Dev e atribuição team + Dev.
- Criação automática da Comunidade 1:1.
- Auditoria inicial, autorização e isolamento por projeto.
- Arquivar, excluir e restaurar conforme políticas aprovadas.

**Resultado esperado:** contas globais criam e acessam projetos privados independentes, com governança, autorização e ciclo de vida coerentes. Não inclui Jira funcional, workflow completo de tarefas, GitHub, chat completo, homepage detalhada, calendário, dashboards, alertas avançados ou assistente inteligente.

### Fase 2 — Jira e fluxo de tarefas

- Jira Cloud e vínculo 1:1 entre projeto Vulpeswork e projeto Jira.
- Sincronização bidirecional de campos nativos e dados internos separados.
- Tipos/campos/estados conforme configuração Jira.
- Criação/edição de tickets conforme papel, atribuição e anexos.
- Execução, dúvidas, revisão técnica, aprovação final do Master e histórico por rodada.
- Critérios de aceitação, checklists, dependências, bloqueios e tratamento de conflitos.

### Fase 3 — Homepage, Meu Trabalho, calendário e documentação

- Homepage com lua, atalhos personalizados e indicadores por papel.
- Cards informativos editáveis por Master/PO, com conteúdo, anexos e histórico.
- Visões de épicos/User Stories e calendário de sprints, prazos, entregas e revisões.
- Meu Trabalho, painéis laterais, favoritos, recentes, filtros e busca contextual.

### Fase 4 — Comunicação e notificações

- Comunidade, canais Geral/Avisos/time/privados e mensagens de texto.
- Respostas, menções, anexos, fixação, edição própria, auditoria de exclusão.
- Discussões contextuais, notificações individuais e preferências.
- E-mail por SMTP/provedor configurado, fila, retentativas e registro de falhas.
- Mensagens privadas globais 1:1 conforme política aprovada; grupos privados ficam para futuro distante.

### Fase 5 — GitHub e ferramentas de desenvolvimento

- Vários repositórios GitHub por projeto; leitura de commits, branches, PRs e eventos.
- Relação entre PRs e tickets; templates e validações de padrões.
- Geradores de branches, commits e descrições de PRs.
- Operações de escrita somente com autorização explícita e auditada.

### Fase 6 — Alertas, automações e governança avançada

- Alertas com categorias, severidade, deduplicação, reconhecimento e resolução.
- Alertas de dependências, bloqueios, integrações, revisão e padrões.
- Automações configuráveis, histórico, simulação e limites contra loops/duplicação.
- Project Health e auditoria ampliada.

### Fase 7 — Indicadores avançados e gestão do projeto

- Dashboards personalizáveis e templates compartilháveis.
- Indicadores próprios do Vulpeswork; planejamento de capacidade.
- Mapa de dependências/caminho crítico, decisões técnicas, marcos e releases.
- Busca global, Command Palette, filtros e modelos de projeto.

### Fase 8 — Inteligência e expansão futura

- Assistente inteligente para consultas, sugestões e ações explicitamente autorizadas.
- Extensão VS Code, aplicativo mobile/PWA e mapa técnico.
- Personalização avançada e novas integrações.
- Evolução do construtor visual de automações.

---

## 21. Decisões aprovadas

Esta seção consolida decisões explicitamente aprovadas pelo mantenedor e atualizadas em 08/12/2026.

### 21.1 Produto e fronteiras

- Vulpeswork centraliza operação e colaboração escrita de equipes de desenvolvimento, integrando Jira e GitHub sem substituí-los.
- Jira é fonte oficial dos campos nativos dos tickets; GitHub é fonte oficial dos dados nativos de repositório.
- Vulpeswork mantém dados próprios de governança, comunicação, execução, revisão, aprovação, documentação, alertas, auditoria e preferências.
- Conta global pode participar de vários projetos privados; papel é definido por projeto.
- Projeto é a fronteira central de isolamento. Organização empresarial obrigatória não será criada.
- Comunidade é criada automaticamente e tem relação 1:1 com projeto.
- Um projeto pode conectar vários repositórios GitHub.
- Um projeto Vulpeswork associa-se a exatamente um projeto Jira; cada projeto Jira, no máximo, a um projeto Vulpeswork. Jira Cloud primeiro; Data Center futuro.
- Comunicação inicial substitui apenas a comunicação escrita de trabalho; voz/vídeo/reuniões/compartilhamento de tela não fazem parte do escopo inicial.

### 21.2 Criação, titularidade e ciclo de vida

- Cadastro é aberto; qualquer conta cadastrada pode criar projetos próprios.
- Criador é titular inicial. Quando `require_master = true`, assume Master por padrão; quando `require_master = false`, pode deixar Master ausente e assumir PO como seu único papel se `require_po = true`.
- `require_master` e `require_po` são independentes.
- Master opcional pode estar ausente sem marcar o projeto como falho; ações exclusivas de Master ficam indisponíveis.
- Se Master é obrigatório e está ausente, aplica-se `governance_limited`.
- PO obrigatório exige exatamente um PO ativo; se houver Master ativo, PO deve ser outra pessoa. Sem Master ativo, o criador pode ser o PO único e o único membro.
- Se o criador assumir Master e ainda não houver PO distinto, o projeto nasce/persiste como rascunho com Comunidade 1:1; só ativa após convite aceito e atribuição efetiva do PO, ou após desativação prévia de `require_po` e revalidação das demais condições.
- Criador original, titular atual e Master são conceitos diferentes.
- Titularidade pode ser transferida por processo formal, independente do fluxo Master, antes de o titular atual sair.
- Titular controla arquivamento, exclusão e restauração; não recebe automaticamente permissões de Master nem conteúdo privado.
- O futuro titular não se torna Master automaticamente.

### 21.3 Papéis e governança

- Papéis de projeto: Master, PO, Dev e Guest; uma pessoa possui apenas um papel por projeto.
- No máximo um Master por projeto; Master/PO obrigatórios são pessoas distintas.
- Somente Master administra memberships, convites, papéis e times.
- PO pode editar tickets e anexos, mas não cria tickets; não administra membros/time.
- Dev não cria nem edita tickets no modo normal; executa e pode revisar trabalho de outro Dev quando designado; nunca revisa o próprio trabalho.
- Master e PO não executam nem revisam tarefas de desenvolvimento no modo normal; Master faz aprovação final.
- Guest recebe permissões específicas configuráveis; criador configura a matriz inicial, Master administra alterações posteriores.
- Não existe papel de líder de time.
- Modo Solo é uma política operacional, não um quinto papel; exceção de revisão independente é explícita e auditada.
- Administração global é separada e não concede acesso automático a conteúdo de projeto.

### 21.4 Times, tarefas e integrações

- Dev pode participar de vários times do projeto; time pertence a um projeto.
- Tarefa pode ser atribuída a time, Dev, ou ambos; Dev individual simultâneo deve pertencer ao time.
- Jira mantém tipos e campos nativos; conflitos não são sobrescritos silenciosamente.
- Fluxo de execução, revisão e aprovação registra executor, revisor, Master aprovador, versões/evidências, datas e justificativas.
- Alteração relevante após revisão deve invalidar/reabrir aprovação por critério objetivo.
- GitHub App será avaliada como mecanismo principal de autorização, sem antecipar implementação.
- Escritas em repositórios dependem de autorização explícita e auditoria.

### 21.5 Comunicação, homepage e dados

- Comunidade inclui Geral, Avisos, canais de time e canais privados adicionais.
- Apenas Master cria canais e supervisiona canais; Avisos é leitura geral e publicação do Master.
- Master/Admin global não acessam automaticamente conversas privadas.
- Autor pode editar a própria mensagem com indicação visual; exclusão deixa registro de auditoria.
- Conversas privadas globais 1:1 são futuras; grupos privados ficam para futuro distante.
- Homepage tem lua complementar, atalhos flutuantes horizontais/diagonais customizáveis por usuário/projeto sem limite rígido de quatro, e cards informativos abaixo.
- Dev/Master/PO recebem indicadores adequados ao seu papel; PO tem indicador de itens que precisam de atualização.
- Dashboards pessoais podem usar templates compartilhados sem compartilhar automaticamente preferências.
- Analytics legado permanece em Streamlit durante migração gradual a React.
- Arquivos devem usar armazenamento de objetos, scan/validação e URLs temporárias; não armazenar binário como padrão no PostgreSQL.

### 21.6 Identidade visual

- Tema escuro por padrão.
- Raposa natural/ orgânica como elemento principal; lua complementar.
- Efeitos luminosos discretos e elegantes.
- Paleta-base `#09171F`, `#CEA17A`, `#3E4E5A`.
- Funcionalidade, legibilidade e acessibilidade prevalecem sobre efeitos visuais.

---

## 22. Decisões e parâmetros ainda em aberto

As decisões D-01/D-02, D-03, D-05, D-06, D-07, D-15, D-16 e D-17 já foram aprovadas e não são gates de produto pendentes. A tabela abaixo mantém somente questões ainda abertas e os parâmetros técnicos/de produto não fechados. Consulte o [registro V1.2](decisions/registro-decisoes-produto-v1.2.md) como fonte única de status.

| ID | Questão pendente | Impacto | Quando fechar | Orientação atual |
|---|---|---|---|---|
| D-08 | Parâmetros operacionais da recuperação excepcional de Master: inatividade mínima, período de espera, evidência e nível de verificação reforçada | Recuperação de governança sem takeover indevido | M4, antes de expor o fluxo excepcional | Propor valores e cenários; manter separados da transferência normal; auditar cada etapa; não dar acesso privado automático ao administrador global. Não bloqueia M1 |
| D-09 | Critério objetivo para invalidar aprovação técnica após mudança de código | Validade da revisão e evidência aprovada | Antes do fluxo Jira/revisão da Fase 2 | Vincular aprovação a commit/árvore/PR e invalidar quando a referência aprovada mudar materialmente |
| D-10 | Provedor SMTP, limites de anexos e quotas | Operação de e-mail e arquivos | Antes de e-mail/uploads em produção | Abstrair provedor e configurar limites por ambiente/plano; quotas explícitas. Não bloqueia a preparação documental nem o planejamento de M1; manter estratégia de e-mail de desenvolvimento/teste como gate próprio de M1 |
| D-11 | Suporte futuro ao Jira Data Center | Arquitetura de integração e compatibilidade | Antes de priorizar Data Center, após Jira Cloud | Manter portas/adaptadores isolados; não adicionar compatibilidade antecipada à primeira entrega |
| D-12 | GitHub App: autorização detalhada, eventos e escopos mínimos | Segurança de repositórios | Antes da Fase 5 | Pedir somente permissões mínimas por instalação e separar leitura/escrita |
| D-13 | Mensagens privadas globais 1:1: política de edição, remoção, retenção e exportação | Privacidade e ciclo de vida de dados | Antes da Fase 4 | Participantes como únicos leitores por padrão; acesso excepcional separado, justificado e auditado |
| D-14 | Biblioteca de componentes/widgets e contratos para dashboards compartilháveis | Portabilidade de modelos e evolução de UI | Antes da Fase 7 | Definir contratos versionados e validar permissões/fonte dos dados ao importar template |
| G-M2-01 | Criador com `require_master=false` e `require_po=false` | Membership inicial e capacidade administrativa mínima | Antes de M2 | Avaliar alternativas sem atribuir papel ou privilégio por suposição |
| G-M2-02 | Descoberta de projetos pelo titular sem membership | Ações de ciclo de vida sem leitura privada | Antes dos fluxos correspondentes em M2/M6 | Avaliar visão/endpoints restritos a metadados mínimos |

Outras escolhas de implementação — por exemplo, nomes físicos de tabelas, tipos SQL, parâmetros de sessão, quotas técnicas, índices, constraints e política RLS — devem ser fechadas no documento técnico/ADR correspondente. Elas não alteram as regras de produto aprovadas e não devem ser inventadas silenciosamente durante a implementação.

A Fase 1 foi autorizada pelo mantenedor em 17/12/2026, tendo M1 em execução. M1.0 e M1.1 foram validados pelo mantenedor. M1.2 (autenticação local e rate limiting), M1.3 (sessões cookie/CSRF e auditoria global) e M1.4 (Google OIDC e associação explícita) estão implementados na cópia de trabalho e aguardam a validação integrada combinada após M1.4. AUTH-01 e AUTH-02 foram aprovadas em 17/12/2026; seus parâmetros e decisões técnicas estão no [registro de decisões](decisions/registro-decisoes-produto-v1.2.md) e nas ADRs. O CI completo será checkpoint de encerramento da Fase 1. A aceitação de um milestone não aprova automaticamente M2–M8. D-08 permanece gate de M4; D-10 é necessário antes da operação correspondente em produção.
---

## 23. Critérios gerais de qualidade

Antes de considerar um módulo pronto, verificar:

- A permissão é validada no backend?
- Os dados de outros projetos estão isolados?
- O usuário entende o que pode e não pode fazer?
- Os estados de carregamento, vazio, erro e sucesso estão previstos?
- Operações externas informam se foram concluídas ou falharam?
- A interface não indica sucesso antes da confirmação?
- A ação fica registrada no histórico quando necessário?
- Notificações são enviadas somente às pessoas certas?
- O usuário é levado ao contexto correto ao abrir uma notificação?
- Dados externos mantêm referência ao item original no Jira ou GitHub?
- O sistema evita duplicações em sincronizações e reenvios?
- Alertas repetidos são agrupados ou deduplicados?
- A experiência respeita os papéis, inclusive de convidados?
- A interface funciona sem depender exclusivamente de cores, animações ou ícones?
- A identidade visual permanece consistente e legível em telas menores?
- A automação registra o que fez e permite diagnosticar falhas?

---

## 24. Glossário

| Termo | Significado neste documento |
|---|---|
| Master | Papel administrativo operacional do projeto. Pode haver no máximo um ativo; sua obrigatoriedade depende de `require_master`. |
| PO | Product Owner; quando obrigatório deve ser distinto do Master; pode editar tickets e documentação, acompanha planejamento/alertas, mas não administra membros nem executa/revisa tarefas de desenvolvimento no modo normal. |
| Dev | Desenvolvedor que executa tarefas e pode revisar trabalho de outro Dev quando designado, inclusive entre times; nunca revisa o próprio trabalho. |
| Guest (convidado externo) | Papel de projeto com permissões específicas e limitadas, selecionadas por projeto. |
| Épico | Agrupamento de trabalho de maior escopo no Jira. |
| User Story | História de usuário que descreve uma necessidade ou valor. |
| Task | Unidade de trabalho ou tarefa. |
| Subtarefa | Unidade menor vinculada a outra tarefa. |
| Branch | Ramificação de trabalho no Git. |
| Commit | Registro de uma alteração no repositório. |
| Pull Request (PR) | Solicitação para revisar e integrar alterações. |
| Sprint | Período de trabalho planejado pela equipe. |
| Webhook | Evento enviado por um serviço externo quando algo acontece. |
| SMTP | Protocolo utilizado para envio de e-mails. |
| PWA | Aplicação web que pode oferecer experiência semelhante à de um aplicativo. |
| Command Palette | Paleta de pesquisa e comandos acionada por atalho de teclado. |
| Project Health | Visão consolidada de riscos, pendências e condição do projeto. |
| Fonte de verdade | Sistema responsável pela manutenção principal de determinado dado. |
| Titular atual | Pessoa com poderes específicos de titularidade do projeto, transferíveis por processo formal e distintos do papel Master. |
| `governance_limited` | Estado de governança quando `require_master = true` e não há Master ativo. |
| Modo Solo | Política operacional para projeto com uma única pessoa; não é papel e registra exceção à revisão independente. |

---

## Próximo passo recomendado

A V1.2 passa a ser a fonte normativa do produto. A preparação documental está separada da arquitetura técnica atual e do backlog detalhado da Fase 1. Antes de iniciar a implementação, o mantenedor deve aprovar o pacote V1.2 e fechar os gates de governança/autenticação indicados no backlog, sem reabrir decisões já aprovadas.
