# Relatório de execução — Pré-Fase 1 Vulpeswork V1.2

- **Data:** 08/12/2026.
- **Entrada:** `Vulpes_Work.zip` e `Prompt_Pre_Fase_1_Consolidacao_Vulpeswork(1).md`.
- **Natureza:** consolidação documental e conceitual; não inicia a Fase 1.
- **Resultado:** documentação V1.2 preparada para revisão e aprovação do mantenedor, com decisões pendentes identificadas.

## 1. Resumo executivo

O repositório recebido foi inspecionado antes das alterações. A fonte normativa do produto foi atualizada para V1.2, preservando os requisitos anteriores que não foram substituídos pelas decisões mais recentes. Foram criados o modelo de domínio-alvo, a matriz de permissões, os fluxos de governança, as fronteiras de integração, o registro único de decisões, o roadmap e o backlog detalhado da Fase 1.

O README e os índices foram atualizados. A arquitetura técnica atual pós-Fase 0 foi descrita separadamente do domínio-alvo, e as divergências entre o código existente e o produto aprovado foram registradas sem alterar o runtime. Os registros locais ignorados de `docs/fase-0/` foram preservados e receberam notas de proveniência/supersessão quando necessário. `docs/archive/` foi preservado.

## 2. Estado Git inicial e final

| Item | Estado inicial | Estado final |
|---|---|---|
| Branch | `chore/phase-0-restructure` | `chore/phase-0-restructure` |
| HEAD | `708d09e47b983f70176e1d86a935897f10f0c95a` | Inalterado |
| Upstream local | `origin/chore/phase-0-restructure` | Inalterado |
| Diferença local HEAD/upstream | 0 à frente / 0 atrás | 0 à frente / 0 atrás, conforme refs armazenadas no ZIP |
| Working tree | Limpa; sem staged, unstaged ou untracked não ignorados | Alterações documentais rastreadas e novos documentos não staged; nenhum arquivo funcional alterado |
| `.git/` | Presente | Preservado |
| Commits locais | Nenhum novo | Nenhum criado |
| Push/publicação | Não executado | Não executado |

Remoto configurado no ZIP: `https://github.com/C1dneve/Vulpes_Work`. A consulta `git ls-remote` falhou por indisponibilidade de resolução DNS no ambiente. Portanto, o alinhamento 0/0 é somente com a referência upstream local armazenada no ZIP, não é uma verificação independente do estado atual do GitHub.

O mantenedor informou que as alterações anteriores já estavam enviadas ao GitHub e que a estabilização/GitHub Actions foi aprovada. Esta confirmação foi preservada como informação do mantenedor, sem inventar SHA, número de workflow ou log remoto.

## 3. Documentos criados

- `docs/README.md` — índice documental.
- `docs/architecture/modelo-dominio-alvo-v1.2.md` — entidades conceituais, cardinalidades, fronteiras e estados do domínio.
- `docs/architecture/matriz-permissoes-v1.2.md` — permissões por papel, recurso, titularidade, Guest e exceções de governança.
- `docs/architecture/fluxos-governanca-v1.2.md` — criação, transferência Master, transferência de titularidade, ausência de Master, Modo Solo e ciclo de vida.
- `docs/architecture/integracoes-e-fronteiras-v1.2.md` — fontes de verdade, Jira, GitHub, autenticação, comunicação, arquivos e recomendações técnicas.
- `docs/decisions/registro-decisoes-produto-v1.2.md` — registro único de decisões aprovadas, propostas, pendentes e substituídas.
- `docs/roadmap/fases-e-marcos-v1.2.md` — fases 0 a 8, dependências e milestones.
- `docs/roadmap/backlog-fase-1-v1.2.md` — backlog detalhado, dependências, critérios de aceite, testes esperados e gates da Fase 1.
- `docs/EXECUCAO_PRE_FASE_1_V1.2.md` — este relatório.

## 4. Documentos rastreados atualizados

- `README.md` — status, arquitetura, links normativos e alertas sobre divergência as-is/alvo.
- `docs/DOCUMENTO_GERAL.md` — promovido de V1.1 para V1.2; sumário, produto, isolamento, titularidade, papéis, permissões, governança, roadmap, decisões aprovadas/abertas e glossário revisados.
- `docs/architecture/to-be.md` — atualizado para descrever somente a baseline técnica efetivamente observada no ZIP; inclui divergências para o domínio-alvo.
- `docs/development/analytics-migration-reference.md` — referência à fonte normativa atualizada para V1.2.
- `docs/development/local-setup.md` — comandos e limites de validação descritos sem alegar testes executados nesta tarefa.
- `docs/operations/docker-compose.md` — nota de proveniência sobre a confirmação posterior de estabilização pelo mantenedor.

## 5. Registros locais históricos preservados

Os caminhos abaixo continuam ignorados por `.gitignore`, de acordo com a política preexistente, mas permanecem incluídos no ZIP de entrega:

- `docs/fase-0/13-backlog-fase-1.md` — identificado como backlog histórico preliminar, substituído pelo backlog normativo V1.2.
- `docs/fase-0/21-estabilizacao-pre-fase-1.md` — preservado como relatório do snapshot histórico; adicionada nota posterior com a confirmação do mantenedor de que a estabilização e o GitHub Actions passaram.
- `docs/fase-0/22-atualizacao-documentacao-e-decisoes-permissoes.md` — identificado como registro histórico supersedido pela V1.2.
- `docs/archive/` — preservado, sem remoção.

Nenhum arquivo foi movido ou removido. `.gitignore` não precisou ser alterado: os novos documentos normativos estão em caminhos versionáveis e as exclusões locais, segredos, logs, ambientes, builds e dependências foram mantidos.

## 6. Divergências relevantes identificadas

A implementação atual ainda reflete uma baseline anterior ao domínio V1.2. Em particular:

1. O runtime atual usa `Organization`/`tenant_id` como raiz de tenancy; o domínio-alvo torna o Projeto a fronteira de isolamento e não exige Organização empresarial.
2. A baseline atual usa `OrganizationMembership`, `CommunityMembership` e `RoleBinding` com papéis/escopos diferentes; o alvo requer membership e papéis Master, PO, Dev e Guest por projeto.
3. O modelo atual de Projeto não representa explicitamente `created_by`, titularidade atual, `require_master` e `require_po` conforme a V1.2.
4. A relação física atual entre Projeto e Comunidade não demonstra a cardinalidade 1:1 exigida conceitualmente.
5. A spike `spikes/rls/` permanece isolada; não há evidência suficiente para declarar RLS integrado ao runtime.

Essas divergências foram registradas em `docs/architecture/to-be.md` e refletidas no backlog Fase 1 como trabalho futuro. Não foi tentada uma adaptação por renomeação superficial de entidades; a migração de dados e invariantes deve ser especificada antes da implementação.

## 7. Diagramas e validações documentais

Foram incluídos 12 blocos Mermaid distribuídos nos documentos de modelo, fluxos, integração, backlog e roadmap, cobrindo os temas obrigatórios do prompt: conta e isolamento, Projeto/Comunidade/Times, criador/titular/Master, criação, transferências, ausência de Master, Solo, atribuição/revisão, Jira e dependências de fases.

Validações executadas nesta tarefa:

- Inspeção do conteúdo e da estrutura do ZIP, incluindo `.git/`.
- Inspeção de branch, HEAD, upstream, status inicial/final e diff.
- Conferência de que novos documentos normativos não são ignorados pelo Git.
- Verificação de links Markdown relativos e âncoras locais nos 22 arquivos Markdown presentes na cópia, incluindo os registros locais ignorados: nenhum destino/âncora quebrado encontrado.
- Verificação de cercas de código Markdown: sem cercas desbalanceadas.
- `git diff --check`: aprovado após correção de whitespace nos arquivos rastreados alterados.
- Verificação de whitespace nos novos documentos normativos: sem espaços finais.
- Inspeção manual dos diagramas Mermaid e das distinções entre decisão aprovada, proposta e pendência.

Validações não executadas nesta tarefa:

- Testes unitários/integração das aplicações, builds do frontend, lint/typecheck, Docker/Compose, migrations, Gitleaks ou chamadas de integração externa.
- Consulta verificável ao GitHub remoto, devido à falha de DNS.

Como não houve alteração em código funcional, executar novamente testes de aplicação não foi considerado necessário nesta preparação documental. A informação de CI aprovado é confirmação posterior do mantenedor, não execução independente nesta sessão.

## 8. Decisões ainda abertas e gates ao final da primeira execução

A lista abaixo registra o estado ao final da primeira execução da Pré-Fase 1, antes da rodada corretiva pós-revisão. As decisões pendentes então estavam centralizadas em D-01 a D-17 no registro V1.2. O status atualizado após a rodada corretiva está registrado na seção 11; D-04 foi resolvido por decisão posterior do mantenedor.

- D-01/D-02: aceite explícito e membership ativa prévia na transferência de titularidade.
- D-03/D-04: no snapshot da primeira execução, comportamento de PO obrigatório ausente/inativo e criação com `require_po=true` quando o criador está sozinho; D-04 foi posteriormente resolvido nesta rodada corretiva, permanecendo D-03 para eventos posteriores à ativação.
- D-05: lista exata das ações/grants mínimos do Modo Solo; o papel formal PO solo já foi decidido e não será convertido em Dev.
- D-06: permissões finas de Guest.
- D-07: retenção, exclusão definitiva, janela de restauração e exportação.
- D-08: inatividade prolongada/indisponibilidade e recuperação de Master.
- D-15: cardinalidade máxima de PO quando `require_po=false`.
- D-16: política detalhada de convites, verificação/recuperação, expiração, revogação, reenvio, uso único e rate limits.
- D-17 (pendência complementar identificada nesta revisão): momento em que o vínculo final 1:1 com Jira se torna obrigatório, pois o vínculo é aprovado, mas a criação/ativação do projeto antecede a fase de workflow Jira. Esta questão não estava enumerada na lista original do prompt, mas decorre da dependência entre a criação de projeto da Fase 1 e o workflow Jira da Fase 2.

D-09 a D-14 permanecem vinculadas às fases posteriores ou à disponibilização dos recursos correspondentes, conforme o registro de decisões. D-10 deve ser fechado antes de e-mail e uploads entrarem em produção.

Recomendações técnicas, como exigir aceite explícito e membership ativa para nova titularidade, foram marcadas como propostas; não foram apresentadas como decisões já aprovadas.

## 9. Declaração explícita de escopo

**Não houve alteração de código funcional, modelos ORM, migrations de negócio, tabelas/colunas/constraints/índices, APIs, regras executáveis de autorização, telas React, dependências ou comportamento de runtime.** Não foram criados módulos ou endpoints vazios. Não houve movimentação estrutural de código.

As alterações desta execução são documentais e conceituais, dentro das categorias A e B autorizadas no prompt.

## 10. Gate para a Fase 1

**Estado: Fase 1 não iniciada.**

A documentação V1.2 está preparada para revisão e aprovação do mantenedor. Isso **não significa que a Fase 1 foi iniciada ou que todos os gates de implementação estão resolvidos**.

Próximo gate: aprovar o pacote normativo V1.2 e fechar as decisões D-01 a D-08 e D-15 a D-17 nos módulos que serão implementados, além de D-10 antes de disponibilizar e-mail/uploads em produção. Depois disso, a Fase 1 poderá ser especificada tecnicamente com base no backlog, incluindo plano seguro de migração da tenancy atual para isolamento por projeto.

## 11. Rodada corretiva pós-revisão

- **Data:** 08/12/2026.
- **Entrada:** `Vulpes_Work(3).zip` e `Prompt_Rodada_Corretiva_Pre_Fase_1_Vulpeswork(1).md`.
- **Branch de trabalho:** `chore/phase-0-restructure` (mantida durante toda a rodada).
- **HEAD no início:** `708d09e47b983f70176e1d86a935897f10f0c95a` (`708d09e`).
- **Upstream local no início:** `origin/chore/phase-0-restructure`.
- **Working tree no início:** alterações documentais rastreadas em `README.md`, `docs/DOCUMENTO_GERAL.md`, `docs/architecture/to-be.md`, `docs/development/analytics-migration-reference.md`, `docs/development/local-setup.md` e `docs/operations/docker-compose.md`; documentos V1.2 novos não rastreados em `docs/EXECUCAO_PRE_FASE_1_V1.2.md`, `docs/README.md`, `docs/architecture/`, `docs/decisions/` e `docs/roadmap/`. Nenhuma dessas alterações foi descartada.
- **`.git/`:** presente e preservado; histórico recebido mantido.

### 11.1 Estado das referências Git

A branch no início estava 0 commits à frente/atrás de seu upstream empacotado (`chore/phase-0-restructure...origin/chore/phase-0-restructure`). A comparação usando apenas as referências locais empacotadas retornou 2 commits exclusivos da branch atual e 1 exclusivo de `origin/main`; a branch local `main` estava 3 commits atrás de `origin/main`.

Foi tentado `git fetch origin`; o comando falhou com `Could not resolve host: github.com` (código de saída 128). Portanto, as referências `origin/*` usadas nesta rodada são as que vieram dentro do ZIP e podem estar desatualizadas. Não representam verificação do estado remoto atual. O upstream local foi mantido e nenhuma configuração de remote ou referência foi removida.

### 11.2 Correções realizadas

- `README.md`: corrigida a proveniência Git para distinguir working tree do ZIP, alinhamento com upstream próprio e divergência com `origin/main`; removida a afirmação de working tree limpa; regras de criação/PO atualizadas e D-04 removido da lista de gates pendentes.
- `docs/development/analytics-migration-reference.md`: removidas afirmações contraditórias sobre a direção Streamlit → React; a manutenção temporária de Streamlit e migração gradual para React estão descritas como decisão aprovada. Permanecem em planejamento técnico apenas sequência, priorização e decomposição.
- `docs/DOCUMENTO_GERAL.md`: documentados os dois cenários aprovados de criação com `require_po=true`; atualizados a cardinalidade de PO, o resumo de decisões e Modo Solo; D-04 removido das decisões em aberto.
- `docs/decisions/registro-decisoes-produto-v1.2.md`: DEC-008 detalhada; DEC-039 criada; D-04 removido das pendências; PROP-002 marcada como absorvida por DEC-039; D-03 e D-05 preservados com escopos separados.
- `docs/architecture/fluxos-governanca-v1.2.md`: diagrama de criação refeito para mostrar Master obrigatório/opcional, PO solo, criação em rascunho com Comunidade 1:1, convite/aceite/atribuição, alternativa de desativar `require_po` e ativação condicionada; Modo Solo e pós-ativação esclarecidos.
- `docs/architecture/modelo-dominio-alvo-v1.2.md`: cardinalidades, semântica de papéis e estados de rascunho/ativo atualizados; Comunidade 1:1 também no rascunho; criação inicial removida das pendências.
- `docs/architecture/matriz-permissoes-v1.2.md`: PO único sem Master reconhecido como válido; Modo Solo não converte PO em Dev nem concede matriz completa de Dev/Master; permissões mínimas continuam em D-05.
- `docs/roadmap/backlog-fase-1-v1.2.md`: D-04 removido dos gates; os critérios de implementação dos cenários aprovados foram preservados/adicionados em F1-PROJ-02/03 e no uso de convites; F1-GOV-03 limitado à ausência/inatividade de PO após a ativação (D-03).
- `docs/roadmap/fases-e-marcos-v1.2.md`: marco da Fase 1 e critérios de saída alinhados à DEC-039; D-04 retirado dos gates, mantendo D-03 e D-05 como decisões abertas distintas.

### 11.3 Resultado das validações

- Busca textual por afirmações que deixavam em aberto a direção Streamlit → React: nenhuma afirmação normativa contraditória remanescente nos documentos ativos.
- Busca por D-04: não permanece em tabelas de pendências, gates ou dependências abertas; aparece apenas em contexto de histórico/resolução quando necessário.
- DEC-008 e DEC-039 coerentes com os dois cenários de criação; PO solo não é tratado como conflito de papéis.
- Cenário de criador como Master com `require_po=true` não ativa sem PO distinto aceito/atribuído ou desativação prévia da flag.
- Comunidade 1:1 documentada como criada com o Projeto também no rascunho.
- D-03 continua restrito à perda/inatividade/remoção de PO depois da ativação; D-05 continua restrito à lista exata de ações/grants mínimos do Modo Solo.
- Links relativos, âncoras locais, cercas Markdown, diagramas Mermaid e `git diff --check` revisados; resultado registrado na entrega desta rodada.
- Não foram executados testes de aplicação, CI remoto, Docker, migrations ou integrações externas, pois nenhuma funcionalidade/runtime foi alterada.

### 11.4 Estado final, PR e escopo

A branch permaneceu `chore/phase-0-restructure`; não houve troca para `main`, criação de branch da Fase 1, push, abertura/merge de Pull Request, merge, rebase, reset ou reescrita de histórico. Após a revisão do diff, as alterações documentais pretendidas foram registradas em commit local, sem publicação. O HEAD final, a relação final com as referências locais empacotadas e o status de saída são informados no resumo de entrega desta rodada; as referências remotas empacotadas não foram atualizadas por `fetch`.

**Declaração de escopo:** esta rodada alterou somente documentação Markdown e diagramas Mermaid. Não houve alteração em código Python, TypeScript, JavaScript, CSS, HTML, testes, ORM, migrations, APIs, workflows de CI, Docker/Compose, infraestrutura, dependências, lockfiles ou comportamento de runtime. A Fase 1 não começou.

### 11.5 Decisões ainda abertas após a rodada corretiva

- D-01/D-02: aceite explícito e membership ativa prévia para transferência de titularidade.
- D-03: o que ocorre se o PO obrigatório ficar inativo, for removido excepcionalmente ou perder acesso **depois da ativação**.
- D-05: ações/grants mínimos exatos permitidos pelo Modo Solo; sem conversão de PO em Dev e sem matriz completa de Dev/Master.
- D-06: permissões e perfis configuráveis de Guest.
- D-07: retenção, exclusão definitiva, restauração e exportação.
- D-08: inatividade prolongada/indisponibilidade e recuperação de Master.
- D-09 a D-14: decisões para revisão pós-código, SMTP/anexos, Jira Data Center, GitHub App, mensagens privadas 1:1 e widgets/dashboards, nos marcos indicados no registro.
- D-15: cardinalidade máxima de PO quando `require_po=false`.
- D-16: política geral de convites, verificação/recuperação, expiração, revogação, reenvio, uso único e rate limits.
- D-17: momento em que o vínculo 1:1 com Jira se torna obrigatório.

D-04 está resolvido por DEC-039 e não é mais gate pendente.
