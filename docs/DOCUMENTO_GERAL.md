# Vulpeswork — Documento Geral de Planejamento

> **Documento de referência do produto, funcionalidades, experiência e identidade visual**\
> **Versão:** 1.1 — escopo consolidado com regras de governança e permissões aprovadas\
> **Data:** 07/12/2026\
> **Status:** visão, funcionalidades, identidade visual e regras centrais de governança aprovadas pelo usuário; detalhes específicos de convidados, autenticação e integrações permanecem em aberto.

---

## Como interpretar este documento

Este documento reúne a visão do Vulpeswork, as funcionalidades aprovadas durante o planejamento, a identidade visual definida e uma proposta de implementação em fases.

Para evitar confusão entre aprovação de uma ideia e prontidão para desenvolvimento, são utilizadas três distinções:

- **Aprovado no escopo:** a funcionalidade faz parte da visão planejada do Vulpeswork e deve permanecer no roadmap.
- **Planejado para fase futura:** a ideia foi aprovada, mas não faz parte necessariamente da primeira versão utilizável.
- **Decisão técnica em aberto:** a finalidade da funcionalidade está definida, mas detalhes como comportamento, permissões, integração ou tecnologia ainda precisam ser especificados.

A aprovação do escopo não significa que todas as funcionalidades devam ser implementadas simultaneamente. A prioridade é construir uma base confiável, validar os fluxos centrais e evoluir por fases.

## Sumário

1. [Visão do produto](#1-visão-do-produto)
2. [Conceitos e estrutura do sistema](#2-conceitos-e-estrutura-do-sistema)
3. [Papéis, membros e permissões](#3-papéis-membros-e-permissões)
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
18. [Integrações, sincronização e confiabilidade](#18-integrações-sincronização-e-confiabilidade)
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

## 2. Conceitos e estrutura do sistema

### 2.1 Conta, projeto, comunidade, equipe e repositório

- **Conta de usuário:** identidade global utilizada para entrar no Vulpeswork.
- **Projeto:** espaço de trabalho independente, com membros, papéis, configurações, integrações, tarefas e histórico próprios.
- **Comunidade:** espaço de comunicação associado automaticamente a cada projeto. A comunidade representa o projeto dentro do módulo de mensagens.
- **Time:** grupo de membros dentro de um projeto, utilizado para organização, canais e atribuição de trabalho.
- **Papel:** conjunto de permissões que uma pessoa recebe dentro de um projeto.
- **Convidado externo:** pessoa convidada para acessar um projeto com permissões limitadas e configuradas, sem precisar receber as permissões de Master, PO ou Dev.
- **Repositório conectado:** repositório GitHub associado a um projeto do Vulpeswork. Um projeto poderá ter vários repositórios.
- **Integração:** conexão autenticada entre o Vulpeswork e um serviço externo, como Jira ou GitHub.

Uma pessoa poderá participar de vários projetos e ter papéis diferentes em cada um. Exemplo: Master no Projeto A, PO no Projeto B, Dev no Projeto C e convidado em um quarto projeto.

**Regra fundamental:** os dados, integrações, membros e permissões de um projeto devem ficar isolados dos demais. Ser membro de um projeto não concede acesso automático a outro.

### 2.2 Entrada e seleção de projetos — universo de projetos

Após fazer login, o usuário verá os projetos aos quais tem acesso. Cada projeto será representado por um planeta ou corpo celeste, acompanhado do nome e de informações úteis, como o papel do usuário naquele projeto.

A metáfora deve transmitir a sensação de escolher um ambiente de trabalho diferente. A lua e os planetas são elementos da experiência, mas não devem tornar a navegação confusa.

**Requisitos e melhorias aprovadas:**

- Nome do projeto sempre visível; o significado não pode depender apenas da ilustração.
- Identificação do papel do usuário naquele projeto.
- Busca quando houver muitos projetos.
- Ação clara para criar um novo projeto.
- Seletor rápido de projeto dentro da plataforma, sem exigir retorno à tela de entrada.
- Projetos favoritos ou fixados.
- Projetos arquivados em área separada.
- Transições suaves e leves ao trocar de projeto.
- Versão visual simples e rápida, sem depender de animações 3D pesadas.

### 2.3 Criação e convite para projetos

Um usuário poderá criar vários projetos. Ao criar um projeto, o criador será definido como seu Master inicial, e a comunidade correspondente será criada automaticamente. Depois da criação, somente o Master ativo poderá convidar e administrar participantes.

**Fluxo proposto:**

1. Usuário seleciona “Criar projeto”.
2. Informa nome, descrição e configurações iniciais.
3. É definido como Master inicial do projeto.
4. Conecta ou configura Jira e, se necessário, um ou mais repositórios GitHub.
5. Cria ou configura times.
6. Como Master inicial, convida participantes por e-mail ou por link controlado.
7. Define o papel e o time dos participantes e, quando for convidado externo, concede permissões específicas e limitadas.
8. O convidado aceita o convite e passa a ter acesso somente ao projeto correspondente.

**Regras aprovadas de administração e titularidade:** cada projeto terá exatamente um Master ativo por vez. Somente o Master administra membros, convites e atribuições de papel. A transferência de Master é permitida, deve ser registrada na auditoria e deve ocorrer de forma atômica, sem deixar o projeto temporariamente sem Master ou com dois Masters ativos.

**Pontos ainda a especificar:** expiração e revogação de convites, limite de tentativas, quantidade de pessoas com papel PO por projeto e matriz detalhada de acesso dos convidados.

### 2.4 Projetos com múltiplos repositórios GitHub

**Decisão aprovada:** um projeto do Vulpeswork poderá conectar vários repositórios GitHub.

Exemplos de uso:

- Frontend e backend separados.
- Aplicação web, aplicativo mobile e API.
- Serviços ou módulos independentes.
- Repositórios de infraestrutura, documentação ou bibliotecas compartilhadas.

Cada repositório conectado deverá ter identificação própria, estado da integração e permissões conhecidas. O usuário deverá conseguir relacionar tarefas e Pull Requests ao repositório correto.

**Decisões técnicas futuras:** fluxo de autorização da organização GitHub, escopos de acesso, repositório padrão, relacionamento entre ticket e repositório e suporte a repositórios privados.

---

## 3. Papéis, membros e permissões

Os papéis iniciais são **Master**, **PO (Product Owner)** e **Dev**. Cada projeto terá exatamente um Master ativo. O papel PO é distinto do Master; a quantidade máxima de pessoas com papel PO ainda não foi definida explicitamente. O projeto também poderá convidar pessoas externas com permissões limitadas.

**Regra de trabalho:** Master e PO administram, configuram e ajustam o projeto para apoiar os Devs. Eles podem criar e manter documentação do projeto conforme suas permissões, mas não executam tarefas de desenvolvimento nem realizam revisão técnica de entregas. A execução e a revisão técnica do fluxo de desenvolvimento são responsabilidades dos Devs.

### 3.1 Matriz inicial de permissões

| Capacidade | Master | PO | Dev | Convidado externo |
|---|---|---|---|---|
| Ser o Master ativo do projeto | Exatamente um por projeto | Não | Não | Não |
| Administrar membros, convites e papéis | Sim; único responsável | Não | Não | Não |
| Administrar configurações administrativas e acesso | Sim | Não por padrão | Não | Não |
| Criar tickets pelo Vulpeswork | Sim | Não | Não | Não |
| Editar tickets e anexos | Sim | Sim | Não | Não por padrão |
| Executar tarefas de desenvolvimento | Não | Não | Sim, quando atribuído | Não por padrão |
| Criar/editar documentação e cards informativos | Sim | Sim | Não por padrão | Conforme permissão concedida |
| Enviar dúvida ou apontar erro em tarefa | Sim | Sim | Sim | Conforme acesso concedido |
| Realizar revisão técnica de tarefa de Dev | Não | Não | Sim, quando designado; inclusive entre times | Não por padrão |
| Revisar o próprio trabalho | Não se aplica | Não se aplica | Nunca | Não se aplica |
| Aprovar definitivamente uma entrega | Sim; etapa final | Não | Não | Não |
| Criar canais de comunicação | Sim | Não | Não | Não |
| Supervisionar canais da comunidade | Sim | Não | Não | Não |
| Enviar mensagem privada | Conforme associação ao projeto | Conforme associação ao projeto | Conforme associação ao projeto | Conforme permissão concedida |
| Visualizar alertas administrativos | Sim | Sim | Não | Não |
| Consultar histórico | Sim | A definir | A definir | Não por padrão |
| Consultar documentação | Sim | Sim | Sim | Conforme permissão concedida |

A matriz define as regras aprovadas de alto nível. A autorização deverá ser detalhada por recurso e validada no backend; permissões específicas de convidados e visibilidade do histórico ainda precisam de especificação.

### 3.2 Master

- Cada projeto terá exatamente um Master ativo por vez; não haverá múltiplos Masters simultâneos.
- É o único papel autorizado a convidar, adicionar, remover e administrar membros, times de acesso e atribuições de papel, conforme os limites de segurança definidos para o projeto.
- Pode criar tickets pelo Vulpeswork, que devem ser criados também no Jira.
- Pode editar tickets e anexos.
- Administra e ajusta o projeto para apoiar o trabalho dos Devs.
- Não executa tarefas de desenvolvimento nem realiza revisão técnica das entregas.
- Realiza a aprovação final das entregas após a revisão técnica de um Dev.
- É supervisor de todos os canais da comunidade e o único papel autorizado a criar canais.
- Pode criar e editar cards de informações e documentação do projeto.
- Visualiza a central de alertas.
- Pode transferir a função de Master por um processo auditado e atômico, mantendo sempre exatamente um Master ativo.

### 3.3 PO — Product Owner

- Pode editar tickets e anexos; não pode criar tickets pelo Vulpeswork.
- Não pode convidar, adicionar, remover ou administrar membros, convites, times de acesso ou atribuições de papel.
- Pode criar e editar cards de informações e documentação do projeto.
- Administra informações e ajustes do projeto para apoiar o trabalho dos Devs.
- Não executa tarefas de desenvolvimento nem realiza revisão técnica das entregas.
- Visualiza a central de alertas e acompanha User Stories, épicos, entregas e itens que precisam de atualização.
- Não realiza a aprovação final das entregas.

### 3.4 Dev

- Visualiza as tarefas atribuídas a ele e as tarefas para as quais foi designado revisor.
- Não cria nem edita tickets pelo Vulpeswork.
- Pode enviar dúvida ou apontamento sobre erro ao Master, associado ao ticket.
- Executa tarefas de desenvolvimento e envia entregas para revisão.
- Pode revisar tarefas de Devs de qualquer time quando for formalmente designado como revisor.
- Nunca pode revisar o próprio trabalho, mesmo que possua permissões ou pertença a um time diferente.
- Recebe devolutiva quando uma revisão é reprovada.

### 3.5 Convidado externo

**Decisão aprovada:** projetos poderão convidar pessoas externas com permissões limitadas.

O convidado não deve receber automaticamente acesso equivalente a Master, PO ou Dev. O projeto deverá permitir conceder apenas o acesso necessário, por exemplo, visualizar determinadas informações, consultar entregas ou acompanhar um conjunto específico de atividades.

A matriz exata de permissões, visibilidade de canais, mensagens privadas, anexos, histórico e documentação precisa ser definida antes da implementação.

### 3.6 Regras de autorização

- O papel pertence ao projeto, não à conta global.
- Cada projeto deve ter exatamente um Master ativo; não pode existir um período com zero ou mais de um Master ativo.
- Somente o Master pode administrar membros, convites, composição dos times e atribuições de papel. O PO não administra membros.
- A transferência de Master deve ser uma operação atômica e auditada, que substitui o Master atual pelo novo sem violar a regra de unicidade.
- Master e PO não executam tarefas de desenvolvimento nem realizam revisão técnica; suas responsabilidades são gestão, configuração, ajustes do projeto e documentação conforme permissões.
- A revisão técnica é realizada por um Dev designado, inclusive quando pertence a outro time, desde que não seja o autor do trabalho revisado.
- O backend deve validar permissões em toda operação protegida.
- Ocultar botões na interface não é medida suficiente de segurança.
- O acesso a arquivos, mensagens, canais, tickets e dados externos também deve respeitar as permissões.
- Alterações de papel, transferência de Master e mudanças de acesso precisam ser registradas no histórico.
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

A tela de tarefas será uma interface de trabalho integrada ao Jira, e não um sistema paralelo de tickets. O Vulpeswork não pretende eliminar o uso do Jira nem manter uma lista independente que precise ser sincronizada manualmente.

O Master poderá criar tickets pelo Vulpeswork, selecionar o tipo de item e informar os dados necessários. A operação deverá criar o item correspondente no Jira.

Tipos mencionados inicialmente:

- Épico.
- User Story (história de usuário).
- Task.
- Subtarefa.

A nomenclatura e os tipos efetivamente disponíveis deverão respeitar a configuração do projeto Jira conectado. O usuário deve conseguir reconhecer no Vulpeswork o tipo correspondente do Jira.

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

Fluxo planejado:

1. **A fazer:** ticket criado e ainda não iniciado.
2. **Em andamento:** Dev está executando a tarefa.
3. **Em revisão:** Dev concluiu a implementação e enviou para revisão técnica.
4. **Ajustes solicitados:** o revisor reprovou e justificou o motivo.
5. **Aguardando aprovação do Master:** revisão técnica foi aprovada.
6. **Aprovada:** Master deu a aprovação final.

A execução e a revisão técnica de tarefas de desenvolvimento são responsabilidades dos Devs. Master e PO não são executores nem revisores técnicos; atuam na gestão, nos ajustes do projeto e na documentação para apoiar os Devs. O revisor deve ser um Dev formalmente designado, pode pertencer a qualquer time do projeto e nunca poderá ser o mesmo Dev que executou o trabalho. Uma reprovação deverá exigir justificativa escrita. A devolutiva ficará registrada no histórico da tarefa.

**Regras complementares:**

- Registrar quem executou, quem revisou e quem aprovou.
- Registrar datas de início, envio para revisão, revisão, devolução e aprovação final.
- Ao solicitar ajustes, devolver a tarefa ao Dev responsável, mantendo o histórico anterior.
- Após uma nova entrega, exigir nova revisão técnica.
- A revisão pode ser atribuída a Dev de outro time, desde que elegível e diferente do autor da implementação.
- Invalidar ou reabrir a aprovação técnica se ocorrer uma alteração relevante após a revisão, conforme regra a definir.
- Somente o Master realiza a aprovação final após a revisão técnica; PO não substitui o Master nessa etapa.
- Master e PO podem criar ou manter documentação do projeto, mas não entram no fluxo de execução/revisão das tarefas de desenvolvimento.
- A tarefa só deve ser considerada definitivamente concluída após a aprovação final, mesmo que o trabalho de desenvolvimento já esteja pronto.

**Separação essencial:** o estado do ticket no Jira e o estado do fluxo interno de revisão do Vulpeswork são conceitos relacionados, mas distintos. O mapeamento entre eles precisa ser explícito.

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

- Lua central como elemento visual complementar da identidade.
- Quatro cards flutuantes: dois à esquerda e dois à direita.
- Cada card será um atalho personalizável pelo usuário para uma área do Vulpeswork, como um canal, uma tela ou uma seção importante.
- Indicadores de pendências posicionados acima da região da lua e dos atalhos.
- Os indicadores devem ser adaptados ao papel atual do usuário.

**Indicadores propostos por papel:**

| Papel | Indicadores principais |
|---|---|
| Dev | Tarefas atribuídas pendentes, tarefas em andamento, revisões que precisa realizar, tarefas devolvidas e prazos próximos. |
| Master | Tarefas aguardando aprovação final, tarefas atrasadas, tarefas sem responsável, revisões paradas e falhas críticas de integração. |
| PO | Tarefas que precisam de atualização, itens aguardando definição, entregas próximas, User Stories incompletas e tarefas bloqueadas. |

Os indicadores devem ser clicáveis e levar o usuário à lista já filtrada correspondente.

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

Estrutura inicial:

- Canal geral.
- Canal de avisos.
- Canais específicos dos times.
- Outros canais criados pelo Master.

O Master será supervisor de todos os canais e será o único papel autorizado a criar canais, conforme regra atual. A possibilidade de canais públicos e privados e a visibilidade de cada time precisam ser especificadas.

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

**Decisão aprovada:** haverá conversas privadas entre usuários.

As mensagens privadas serão uma função própria do Vulpeswork, além dos canais de comunidade. O acesso às conversas deverá respeitar a associação dos participantes aos projetos e as políticas de privacidade definidas.

Pontos ainda a especificar:

- Se conversas privadas poderão incluir pessoas de projetos diferentes.
- Se mensagens privadas terão anexos, respostas e menções.
- Regras de edição e exclusão de mensagens.
- Retenção e exportação de conversas.
- Tratamento de contas removidas de um projeto.
- Limites de supervisão administrativa: a supervisão dos canais pelo Master não deve ser interpretada automaticamente como acesso irrestrito a mensagens privadas.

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

A tela de alertas será restrita inicialmente a Master e PO. Os alertas deverão considerar eventos do GitHub, Jira e do próprio Vulpeswork.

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

A tela de indicadores aproveitará dados do Jira, GitHub e, futuramente, dados próprios do Vulpeswork. Cada usuário poderá adicionar, remover, reorganizar e personalizar os gráficos que deseja acompanhar.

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
| Homepage | Lua central, quatro atalhos flutuantes e indicadores de pendências. |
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

## 18. Integrações, sincronização e confiabilidade

### 18.1 Jira

O Vulpeswork deverá conectar-se a um projeto Jira e mapear tipos, campos, estados e sprints disponíveis. A quantidade de conexões Jira permitidas por projeto do Vulpeswork ainda deverá ser definida.

Questões técnicas:

- Jira Cloud, Jira Data Center ou suporte a ambos.
- Campos obrigatórios e opcionais.
- Mapeamento entre estados externos e estados internos.
- Tratamento de alterações feitas diretamente no Jira.
- Tratamento de anexos e limites da API.
- Permissões necessárias para cada operação.

### 18.2 GitHub

Um projeto do Vulpeswork poderá conectar vários repositórios GitHub. A conexão deverá indicar repositório, organização, permissões e estado da sincronização.

Questões técnicas:

- Fluxo de autorização e instalação.
- Escopos mínimos de acesso.
- Repositórios privados e organizações.
- Relação entre repositório, ticket e Pull Request.
- Eventos recebidos por webhook.
- Operações de leitura e escrita disponíveis em cada fase.

### 18.3 Sincronização e fonte de verdade

Recomenda-se utilizar webhooks quando disponíveis para receber alterações com rapidez, complementados por rotinas de reconciliação quando necessário.

A integração precisa considerar:

- Tentativas de reenvio com espera progressiva.
- Identificadores externos para evitar duplicação.
- Idempotência: receber o mesmo evento mais de uma vez não deve duplicar a operação.
- Registro de erros e possibilidade de reprocessamento.
- Proteção de tokens e segredos.
- Limites de requisições das APIs.
- Conflitos quando o mesmo dado for alterado em mais de um lugar.
- Indicador de saúde da integração.

**Fonte principal sugerida:**

| Informação | Fonte principal sugerida |
|---|---|
| Tickets, tipos e sprints | Jira |
| Commits, branches e Pull Requests | GitHub |
| Revisões internas e aprovação final | Vulpeswork |
| Comunidade, mensagens e canais | Vulpeswork |
| Documentação e cards do projeto | Vulpeswork |
| Membros, papéis e permissões no Vulpeswork | Vulpeswork |
| Notificações e preferências | Vulpeswork |
| Auditoria das ações no Vulpeswork | Vulpeswork |
| Configurações internas e automações | Vulpeswork |

O mapeamento final deverá ser validado antes da implementação da sincronização.

### 18.4 Serviço de e-mail

O envio de e-mail deverá ocorrer por uma camada desacoplada do restante do sistema. SMTP é uma possibilidade, mas o desenho deve permitir utilizar outro provedor futuramente.

### 18.5 Operações externas e feedback

Operações como criar ticket, alterar dados no Jira, criar recursos no GitHub ou enviar e-mail precisam ter estados claros:

- Pendente.
- Em processamento.
- Concluída.
- Falhou e pode ser tentada novamente.
- Falhou e exige intervenção.

A interface não deve indicar sucesso antes de receber confirmação. Quando a operação falhar, o usuário deverá receber uma explicação compreensível e um caminho seguro para tentar novamente, quando aplicável.

---

## 19. Segurança, privacidade e governança

Requisitos transversais:

- Controle de acesso por projeto e por ação, validado no servidor.
- Isolamento de dados entre projetos.
- Armazenamento seguro de tokens e segredos de integração.
- Nunca expor credenciais de API ou SMTP no frontend.
- Registro de alterações de papéis, convites e integrações.
- Proteção de links e anexos conforme permissões.
- Política de retenção e exclusão de dados a definir.
- Limites e proteção contra abuso em convites, mensagens e uploads.
- Processo de recuperação de acesso e gestão de sessões.
- Possibilidade de desconectar integrações sem apagar o histórico já registrado.
- Proteção de webhooks e validação de origem dos eventos recebidos.
- Segregação de permissões para convidados externos.
- Auditoria de ações executadas por automações e pelo assistente inteligente.

### 19.1 Auditoria

O histórico geral registrará ações importantes, incluindo:

- Criação e edição de tickets pelo Vulpeswork.
- Alterações de responsáveis, prazos e prioridades.
- Envio, aprovação e reprovação de revisões.
- Alterações de permissões e membros.
- Criação e edição de cards de documentação.
- Criação de canais e alterações de configurações.
- Conexão, desconexão e falhas de integrações.
- Execução e resultado de automações.
- Ações do assistente inteligente que alterem dados ou serviços.

Registros de auditoria deverão ser tratados como append-only na aplicação comum: o usuário não deve conseguir editar ou apagar silenciosamente o registro de uma ação importante.

### 19.2 Privacidade da comunicação

O Master será supervisor dos canais da comunidade, conforme a regra aprovada. Isso não define automaticamente acesso às mensagens privadas entre usuários. A política de privacidade, moderação, retenção e acesso administrativo às mensagens privadas precisa ser definida separadamente.

---

## 20. Roadmap de implementação por fases

O roadmap organiza as funcionalidades aprovadas em entregas progressivas. Ele não representa um cronograma fechado; dependências, riscos e capacidade da equipe deverão ser avaliados antes de definir datas.

### Fase 0 — Especificação, arquitetura e design system

- Refinar requisitos e critérios de aceite dos fluxos centrais.
- Fechar matriz de permissões.
- Definir modelo de conta, projeto, membro, time, convite e convidado.
- Definir estratégia de autenticação e autorização.
- Definir estratégia de integração com Jira e GitHub.
- Definir fonte de verdade e regras de sincronização.
- Consolidar identidade visual e design system inicial.
- Definir padrões de segurança, auditoria e tratamento de falhas.

**Resultado esperado:** decisões estruturais suficientemente claras para iniciar implementação sem retrabalho evitável.

### Fase 1 — Fundação e estrutura multi-projeto

- Cadastro, login e recuperação de acesso.
- Conta global e seleção de projetos com representação visual de planetas/luas.
- Criação de projeto e convite de membros.
- Papéis e permissões por projeto.
- Estrutura de times.
- Suporte inicial a convidados com permissões limitadas.
- Comunidade criada automaticamente junto com o projeto.
- Configurações básicas e auditoria inicial.
- Seletor rápido de projeto e identificação do papel atual.

**Resultado esperado:** usuários conseguem criar projetos, entrar neles e operar com permissões isoladas.

### Fase 2 — Jira e fluxo de tarefas

- Conexão com Jira.
- Mapeamento de tipos, campos e estados.
- Visualização e criação de tickets pelo Vulpeswork.
- Tipos Épico, User Story, Task e Subtarefa, conforme configuração do Jira.
- Atribuição de responsável/time.
- Anexos e edição conforme papel.
- Dúvidas do Dev vinculadas à tarefa.
- Critérios de aceitação e checklists iniciais.
- Fluxo de execução, revisão técnica e aprovação do Master.
- Histórico contextual da tarefa.
- Dependências e bloqueios básicos.
- Sincronização e tratamento de falhas.

**Resultado esperado:** a equipe consegue conduzir o fluxo de tarefas pelo Vulpeswork mantendo o Jira integrado.

### Fase 3 — Homepage, Meu Trabalho, calendário e documentação

- Homepage com lua, quatro atalhos e indicadores por papel.
- Cards informativos editáveis por Master e PO.
- Visão de épicos e User Stories.
- Calendário com sprints, entregas e revisões.
- Meu Trabalho com pendências personalizadas por papel.
- Filtros e links para itens de origem.
- Painéis laterais contextuais.
- Favoritos e itens recentes básicos.

**Resultado esperado:** o usuário entende o projeto e suas próprias pendências sem procurar informações em várias telas.

### Fase 4 — Comunicação e notificações

- Canais gerais, avisos e times.
- Mensagens, respostas, menções e anexos.
- Mensagens privadas entre usuários.
- Discussões vinculadas às tarefas.
- Central de notificações.
- Preferências por usuário.
- Envio de e-mails e templates.
- Fila de envio, tentativas e registro de falhas.

**Resultado esperado:** a equipe recebe informações relevantes e se comunica dentro do projeto.

### Fase 5 — GitHub e ferramentas de desenvolvimento

- Conexão com vários repositórios por projeto.
- Leitura de commits, branches e Pull Requests.
- Vínculo entre PRs e tickets.
- Monitoramento de revisões e eventos de repositório.
- Gerador de branches.
- Gerador de commits.
- Gerador de descrições de Pull Requests.
- Templates por projeto.
- Validações de padrões e alertas iniciais.

**Resultado esperado:** atividades de desenvolvimento ficam conectadas às tarefas e às regras do projeto.

### Fase 6 — Alertas, automações e governança avançada

- Central de alertas com categorias e severidade.
- Deduplicação, reconhecimento e resolução de alertas.
- Alertas de dependências e bloqueios.
- Central de automações com regras prontas.
- Gatilhos, condições e ações configuráveis em evolução.
- Histórico de execuções e simulação de regras.
- Project Health com causas e recomendações.
- Auditoria ampliada de ações e integrações.

**Resultado esperado:** o sistema identifica problemas, reduz trabalho manual e ajuda a equipe a agir antes que pequenos problemas se tornem atrasos maiores.

### Fase 7 — Indicadores avançados e gestão do projeto

- Dashboards personalizáveis.
- Indicadores próprios do Vulpeswork.
- Planejamento de capacidade do time.
- Mapa visual de dependências e caminho crítico.
- Registro de decisões técnicas.
- Marcos e releases.
- Modelos de projeto.
- Checklists avançados.
- Busca global e Command Palette.
- Personalização de painéis e filtros.

**Resultado esperado:** Vulpeswork evolui de centralizador de atividades para uma plataforma de acompanhamento e melhoria do fluxo de desenvolvimento.

### Fase 8 — Inteligência e expansão futura

- Assistente inteligente para consultas, sugestões e ações autorizadas.
- Extensão para VS Code.
- Aplicativo mobile ou PWA.
- Mapa técnico do projeto.
- Personalização avançada de cores e temas pelo usuário.
- Novas integrações além de Jira e GitHub.
- Evolução do construtor visual de automações.

**Resultado esperado:** expandir os pontos de contato e oferecer assistência contextual, mantendo permissões, segurança e identidade visual.

---

## 21. Decisões aprovadas

Esta seção registra decisões confirmadas pelo usuário durante o planejamento. Elas devem ser tratadas como base do escopo, mesmo que a implementação seja distribuída entre fases.

### 21.1 Produto e funcionalidades

- O Vulpeswork complementa Jira e GitHub; não pretende substituí-los.
- Tarefas são tickets integrados ao Jira, não uma lista paralela independente.
- Um projeto poderá conectar vários repositórios GitHub.
- Uma conta poderá participar de vários projetos e ter papéis diferentes em cada um.
- Cada projeto terá uma comunidade criada automaticamente.
- Haverá mensagens privadas entre usuários.
- Poderão existir convidados externos com permissões limitadas.
- O assistente inteligente futuro poderá fazer consultas, sugestões e executar ações autorizadas.
- Tarefas poderão ser bloqueadas por dependências e por bloqueios manuais, com alertas automáticos.
- A central de notificações será individual e poderá usar e-mail como canal complementar.
- O painel de pendências será personalizado conforme o papel do usuário.
- As ideias de automação, geração de branches/commits/PRs, busca global, Command Palette, Meu Trabalho, modo foco, capacidade do time, registro de decisões, releases, Project Health, mapa de dependências, VS Code e mobile fazem parte do roadmap aprovado, distribuídas por fases.

### 21.2 Governança, membros e permissões

- Cada projeto terá exatamente um Master ativo por vez; não haverá vários Masters simultâneos.
- A quantidade máxima de pessoas com papel PO não foi definida explicitamente e permanece como detalhe a confirmar se for necessário limitar.
- Somente o Master pode administrar membros, convites, composição dos times e atribuições de papel. O PO não administra membros.
- Master e PO não executam tarefas de desenvolvimento nem realizam revisão técnica. Podem administrar e ajustar o projeto para apoiar os Devs, incluindo criar e manter a documentação do projeto conforme suas permissões.
- Devs podem revisar tarefas de qualquer time quando forem formalmente designados, mas nunca podem revisar o próprio trabalho.
- A aprovação final das entregas é responsabilidade exclusiva do Master.
- A transferência de Master é permitida, deve ser auditada e deve preservar exatamente um Master ativo durante toda a operação.
- Convidados externos recebem permissões específicas e limitadas; a matriz detalhada de acesso permanece a especificar.

### 21.3 Identidade visual

- Tema escuro como padrão em todas as telas.
- Raposa com estilo natural e orgânico, seguindo a segunda referência visual.
- Iluminação e efeitos discretos e elegantes, priorizando funcionalidade.
- Paleta-base definida pelo usuário: `#09171F`, `#CEA17A` e `#3E4E5A`.
- A raposa é o elemento central da marca.
- A lua é complementar e aparece seletivamente, especialmente na seleção de projetos e na homepage.
- A segunda referência, com raposa em paisagem montanhosa ao luar, define a atmosfera visual principal.
- A primeira referência contribui com organização de interface e linguagem tecnológica, mas efeitos neon não devem dominar.
- Personalização de cores e temas pelo usuário fica para uma fase futura.

---

## 22. Decisões ainda em aberto

A lista abaixo não invalida as decisões aprovadas. São detalhes necessários para transformar o escopo em especificação técnica e critérios de aceite.

### 22.1 Contas, membros e permissões

- [ ] O projeto terá exatamente um PO ou poderá ter mais de uma pessoa com esse papel? A existência de exatamente um Master ativo já está aprovada.
- [ ] Dev poderá consultar todo o histórico do projeto ou somente ações relacionadas a ele e ao seu time?
- [ ] Qual será a matriz detalhada de permissões dos convidados externos?
- [ ] Convidados poderão acessar canais, mensagens privadas, documentos e anexos? Em quais condições?
- [ ] Quais limites e fluxos serão adotados para convite, expiração, revogação e reenvio de convites?

As seguintes regras já estão decididas e não devem voltar a ser tratadas como pendências: existe apenas um Master ativo por projeto; somente o Master administra membros; Master e PO não executam tarefas de desenvolvimento nem fazem revisão técnica; Devs podem revisar entre times quando designados, sem revisar o próprio trabalho; a transferência de Master é auditada e mantém exatamente um Master ativo.


### 22.2 Jira e tarefas

- [ ] Jira Cloud, Jira Data Center ou suporte a ambos?
- [ ] Um projeto do Vulpeswork poderá conectar mais de um projeto Jira?
- [ ] Quais campos serão obrigatórios para cada tipo de ticket?
- [ ] Como será o mapeamento entre estados do Jira e estados internos de revisão?
- [ ] Como tratar alterações feitas diretamente no Jira?
- [ ] Como uma tarefa retornará para ajustes e como uma nova revisão será aberta?
- [ ] Quais alterações invalidam uma aprovação técnica anterior?
- [ ] Como serão gerenciadas tarefas sem estimativa, sem prazo ou sem responsável?

### 22.3 GitHub e repositórios

- [ ] Qual fluxo de autorização será usado para conectar contas e organizações?
- [ ] Quais permissões serão solicitadas para leitura e escrita?
- [ ] Como tickets serão relacionados a repositórios quando um projeto tiver vários?
- [ ] O gerador inicialmente apenas sugerirá/copiará nomes e mensagens ou também criará branches e PRs diretamente?
- [ ] Quais eventos e validações serão obrigatórios no primeiro ciclo de integração?

### 22.4 Comunicação e privacidade

- [ ] Mensagens privadas poderão incluir pessoas de projetos diferentes?
- [ ] Quais recursos estarão disponíveis nas mensagens privadas?
- [ ] Como funcionam edição, exclusão, retenção e exportação de mensagens?
- [ ] Qual é a política de acesso administrativo às mensagens privadas?
- [ ] Como serão definidos canais públicos e privados e a visibilidade dos times?
- [ ] O Master poderá criar canais privados para times específicos?

### 22.5 Notificações, alertas e automações

- [ ] Quais eventos serão enviados imediatamente por e-mail?
- [ ] Quais notificações poderão ser agrupadas em resumos?
- [ ] Qual provedor de e-mail será utilizado inicialmente?
- [ ] Quais categorias e níveis de severidade serão configuráveis pelo projeto?
- [ ] Quem poderá criar, editar e ativar automações?
- [ ] Quais ações exigirão confirmação adicional?
- [ ] Como serão definidos limites para evitar loops e execuções duplicadas?

### 22.6 Identidade visual e interface

- [ ] Qual família tipográfica será adotada?
- [ ] Quais serão os arquivos vetoriais oficiais da raposa?
- [ ] Qual biblioteca de ícones será utilizada?
- [ ] Quais tokens de espaçamento, borda, sombra e animação serão padronizados?
- [ ] Quais níveis de personalização de tema serão oferecidos futuramente?

### 22.7 Dados e operação

- [ ] Quais limites serão definidos para anexos e armazenamento?
- [ ] Qual política de retenção e exclusão de dados será adotada?
- [ ] Quais informações serão exportáveis?
- [ ] Quais ambientes e mecanismos de monitoramento serão necessários?
- [ ] Como serão tratados indisponibilidade, rate limits e mudanças nas APIs externas?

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
| Master | Único responsável administrativo do projeto, responsável por membros, convites, canais e aprovação final das entregas. Cada projeto tem exatamente um Master ativo. |
| PO | Product Owner; pode editar tickets e documentação do projeto, acompanha o planejamento e alertas, mas não administra membros nem executa/revisa tarefas de desenvolvimento. |
| Dev | Desenvolvedor que executa tarefas e pode revisar trabalho de outro Dev quando designado, inclusive entre times; nunca revisa o próprio trabalho. |
| Convidado externo | Participante com permissões limitadas definidas pelo projeto. |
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

---

## Próximo passo recomendado

O documento geral agora reúne a visão do produto, as funcionalidades aprovadas, a identidade visual e um roadmap em fases. A próxima etapa de especificação deverá começar pela **estrutura de projetos, times, membros, convidados e permissões**, pois essas regras afetam praticamente todos os módulos.

Em seguida, recomenda-se detalhar o fluxo **Jira → execução → revisão por outro Dev → aprovação do Master**, com estados, exceções, regras de sincronização e critérios de aceite. Esses dois fundamentos devem ser definidos antes de iniciar a implementação dos módulos dependentes.
