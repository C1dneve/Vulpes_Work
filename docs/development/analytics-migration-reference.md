# Referência de migração do Analytics legado

> **Validação mais recente do mantenedor (05/12/2026):** no Windows PowerShell, `uv sync --frozen --all-groups` instalou as dependências do projeto e `uv run pytest ../../tests/analytics -q` passou com **440 testes**. A saída registrou 1.605 avisos `DeprecationWarning` principalmente por `pd.Timedelta(days=...)` sem unidade explícita de NumPy; não houve falhas. Os registros históricos abaixo permanecem como histórico de tentativas anteriores e não representam o estado mais recente do ambiente.

# Baseline técnica — Development Analytics (Streamlit)

> **Documento técnico de referência, não normativo para o produto completo.** Descreve a aplicação analítica Streamlit existente no snapshot e reúne regras, limitações e registros históricos. A visão e o escopo aprovados do Vulpeswork estão em [`DOCUMENTO_GERAL.md`](../DOCUMENTO_GERAL.md), versão 1.2.
>
> Os checkpoints, números de testes, estados de fases, ADRs e afirmações de validação registrados adiante pertencem às datas indicadas e **não foram revalidados nesta reorganização documental**. A direção de produto está aprovada: o Development Analytics permanece temporariamente em Streamlit, como aplicação independente, enquanto funcionalidades, lógica e gráficos úteis migram gradualmente para React nas fases planejadas. Não descartar a aplicação nem executar uma migração integral de uma só vez sem decisão específica. A sequência técnica, a priorização e a decomposição dessa migração continuam sujeitas a planejamento. Este arquivo é referência técnica do legado e não substitui a decisão de produto nem o roadmap normativo.

## Reestruturação do repositório — revalidação de 05/12/2026

Esta nota registra a execução da reestruturação arquitetural do repositório, sem alterar a responsabilidade do Analytics nem antecipar sua migração para React. A organização interna Streamlit (`application/`, `contracts/`, `domain/`, `services/`, `views/`, `tools/`) foi preservada; apenas ambiente, testes, paths e assets foram isolados/ajustados.

- `apps/analytics-legacy/pyproject.toml` e `uv.lock` permanecem independentes da API; `uv lock --check` passou.
- No ambiente Windows do mantenedor, `uv sync --frozen --all-groups` instalou as dependências com sucesso.
- A suíte completa executou com **440 testes aprovados**, sem exclusões. Foram reportados 1.605 avisos `DeprecationWarning`, principalmente pelo uso de `pd.Timedelta(days=...)` com unidade genérica de NumPy; os avisos não causaram falhas.
- `assets/favicon.png` e `assets/logo_header.png` usados pela aplicação foram recuperados do histórico Git; a arte oficial não foi recriada.
- A migração de gráficos/lógica para React continua gradual e em fases posteriores, conforme a arquitetura e o roadmap do produto.

## Checkpoint do projeto — 30/11/2026

- **Fase 0:** encerrada no fluxo do projeto. O commit `669380d` (`chore(phase-0): stabilize baseline and align project docs`) foi integrado à `main` pelo merge `9ee3963`.
- **Git:** o ZIP recebido contém histórico não raso; `HEAD`, `main`, `origin/main` e `origin/HEAD` apontam para `9ee39639b7c7470de6ccd8941ae3ce9619a002ad`. O mantenedor também forneceu a saída do PowerShell confirmando `main...origin/main`, working tree limpo e remote `origin`.
- **Fase 1:** fase corrente do roadmap, em preparação documental, com mobilização paralela integral definida e ainda condicionada à autorização explícita. As aprovações complementares de 30/11/2026 estão consolidadas no Documento Geral da época, ADR-005/007/012/018 e documentos de gate. Esta atualização não implementa FastAPI, banco, frontend, autenticação ou fluxos de atribuição. O runtime observado continua sendo o Development Analytics em Streamlit.
- **Decisões aprovadas:** além da matriz de permissões e US-10.1, estão fechados polling na Fase 1/webhooks na Fase 2, Owner único e transferência, memberships exigidas, bootstrap controlado, identidade estável Jira, vínculo ativo de atribuição, política fail-closed de evidências, categorias de retenção e SMTP independente. A fila continua condicionada ao spike da ADR-003; prazos quantitativos de retenção não foram aprovados.
- **Proveniência:** os resultados de qualidade e segurança da Fase 0 abaixo foram reportados pelo mantenedor em 28/11/2026; não foram reexecutados nesta atualização documental.

## Evidências reportadas da Fase 0 — 28/11/2026

| Item | Situação atual |
|---|---|
| Identidade Git | Histórico incluído no ZIP confirma `669380d` na branch `chore/phase-0-stabilization` integrado à `main` pelo merge `9ee3963`; `main`, `origin/main` e `origin/HEAD` apontam para `9ee3963`. |
| Working tree | O mantenedor confirmou no clone Windows `## main...origin/main` e ausência de alterações; o ZIP de preparação contém alterações documentais ainda não incorporadas; o prompt histórico Fase 0 permanece como artefato rastreado e não é a instrução vigente. |
| Python 3.12.16 | `uv sync --frozen --all-groups`, Ruff, mypy, pytest e `pip-audit` aprovados; 440 testes e 85% de cobertura. |
| Python 3.13.18 | `uv sync --frozen --all-groups`, Ruff, mypy, pytest e `pip-audit` aprovados; 440 testes e 85% de cobertura. |
| Dependências | `pip-audit`: nenhuma vulnerabilidade conhecida encontrada nas duas execuções. |
| Docker Compose | Configuração e build aprovados; container `healthy`; UID/GID `10001:10001`; `/_stcore/health` HTTP 200; container encerrado após a verificação. |
| Gitleaks | Versão 8.30.1; os comandos `git` e `detect` definidos/compatíveis com o workflow foram executados com `--log-opts="--all"`; 5 commits com alterações, ~3,62 MB, sem achados. Clone não raso. |
| Baseline de testes | Referência `8412ce8` identificada. Comparação AST reportada: 332 corpos de funções `test_*` preservados em `a812380`, com 40 funções adicionadas. O número histórico “224 testes” não é reproduzível a partir do snapshot e não há manifesto para mapear esses itens; não se afirma “224/224”. |
| CI remoto | Captura fornecida pelo mantenedor mostra os 3 checks aprovados após push na branch de estabilização: Python 3.12, Python 3.13 e Gitleaks. A captura não exibe SHA/URL da execução; manter essa proveniência explícita. |
| ADRs | ADRs 001–013 aceitas; ADR-014 pendente; ADR-015 proposta; ADR-016 pendente para a Fase 3; ADR-017 aceita em 29/11/2026; ADR-018 aceita em 30/11/2026. |
| `app.py` | 189 linhas na baseline revisada; o limite operacional desta estabilização é 200 linhas, salvo justificativa documentada. |
| Identidade da interface | Textos ativos atualizados para Vulpes Work; `vulpes-hub` permanece apenas como slug técnico histórico do pacote, sem alterar metadados de distribuição nesta fase. |
| Prompts internos | O HEAD `9ee3963` ainda rastreava `PROMPT_MESTRE_FASE_0.md`, apesar das regras de ignore. O prompt Fase 0 permanece no snapshot como artefato histórico rastreado; não deve ser usado como instrução vigente. O Prompt Mestre da Fase 1 era operacional e foi retirado da documentação ativa nesta reorganização. |

Os resultados de instalação, qualidade, Docker e Gitleaks foram executados pelo mantenedor no Windows/PowerShell em 28/11/2026, conforme saídas fornecidas. A CI remota está documentada a partir da captura fornecida pelo mantenedor; o SHA e o identificador da execução não estavam visíveis na imagem. O fechamento formal foi confirmado posteriormente pelo merge `9ee3963` na `main`; esta atualização não reexecutou os testes.

## Reexecução independente nesta sessão — 27/11/2026 (registro histórico, superado pelas evidências de 28/11/2026)

Os itens da tabela anterior são resultados históricos reportados pelo mantenedor. A tabela abaixo registra somente o que foi repetido nesta sessão no clone recebido; resultados bloqueados não são tratados como aprovados.

| Verificação | Resultado nesta sessão |
|---|---|
| Clone e histórico | Clone Git válido; branch de trabalho `chore/phase-0-stabilization`, baseada no `origin/main` disponível no ZIP. O `git fetch --prune origin` falhou por DNS; as refs remotas não puderam ser atualizadas. |
| Ambiente | Python 3.13.5 e uv 0.10.0. Python 3.12 não estava instalado; o workflow fixa uv 0.13.9. |
| `uv sync --frozen --all-groups` | Bloqueado por falha de DNS ao acessar `files.pythonhosted.org`; o ambiente não foi reproduzido e nenhuma dependência foi atualizada. |
| `compileall` | Aprovado para os módulos da aplicação, testes e ferramentas incluídos no comando. |
| Suíte completa com cobertura | Bloqueada na coleta: cinco módulos de interface falharam por `ModuleNotFoundError: streamlit`, ausente no ambiente. |
| Suíte reduzida com cobertura | 413 testes passaram, com 85% de cobertura no subconjunto, excluindo `test_app_smoke.py`, `test_mvp_app.py`, `test_people_view.py`, `test_timeline_view.py` e `test_ui_components.py`. Não equivale à suíte completa nem ao resultado histórico de 440 testes. |
| Comparação histórica auxiliar | O commit raiz local `8412ce8` permitiu coletar 375 casos com as mesmas cinco exclusões; todos os 375 node IDs também aparecem na suíte atual, que coleta 413 (38 adicionais). Esse commit não foi identificado como a baseline original de 224 asserções, portanto a comparação exigida continua bloqueada. |
| Ruff, mypy e `pip-audit` | Não executados: os respectivos executáveis não estão instalados no ambiente; a sincronização de dependências foi bloqueada. |
| Docker Compose | Não executado: Docker/Compose não estão instalados/disponíveis. Não há evidência nova de build, healthcheck ou usuário não-root. |
| Gitleaks | Não executado localmente: binário ausente. A execução remota #14 terminou com código 1 no job de Gitleaks; a página pública não disponibilizou logs/annotations para classificar o achado. |
| CI Python 3.12/3.13 | Workflow configurado com matriz 3.12/3.13; a execução remota #14 falhou no conjunto. O resultado detalhado dos jobs da matriz não ficou acessível, portanto não foi considerado aprovado. |

A execução remota #14 está em [`GitHub Actions`](https://github.com/C1dneve/Vulpes_Work/actions/runs/46018835837). **Naquela execução de 27/11/2026**, a Fase 0 permanecia aberta pelos bloqueios listados. As pendências de ambiente, Gitleaks local e CI foram posteriormente revalidadas pelo mantenedor em 28/11/2026, conforme a seção de fechamento no fim deste documento. Nenhuma credencial foi usada nem chamada às APIs Jira/GitHub foi feita naquela análise.

## Como executar
O ambiente oficial é reproduzido por `uv.lock` em Python 3.12. Na raiz do projeto:
```bash
uv sync --frozen --all-groups
uv run streamlit run app.py
uv run pytest -q                          # suíte completa (inclui o app inteiro com Jira/GitHub simulados)
uv run python tools/validate_real_apis.py # validação REAL read-only (usa seu .env local; ver "Validação real")
```

## Telas
| Tela | O que responde |
|---|---|
| **Dashboard** | KPIs de sempre + Story Points, Estimado × Registrado, Atrasadas, Inativas |
| **Sprint → Stories** | Por Story: Jira Key, US, título, responsável, status (Jira), Subtasks concluídas/total, **Story Points**, estimado (soma das subtasks), registrado, prazo/situação, nº de branches/PRs/commits e estado de revisão das PRs. Clique numa linha: *Story → Subtasks → Commits* (cada commit só na Subtask cuja chave ele cita) e, em paralelo, *Branches* e *PRs* da Story |
| **Sprint → Progresso** | Burndown (existente) + **Burnup** (escopo × concluído, em issues e em Story Points) |
| **Sprint → Tempo em status** | Matriz task × status (Pendente/Andamento/Análise/Teste/Bloqueada) + tempo no status atual; detalhe por task com nomes reais de status |
| **Agora** | Alertas de severidade alta/média agrupados por tipo; aba com todos os alertas e filtros |
| **Pessoas** | Visão geral **em ordem alfabética** + detalhe por pessoa (Tarefas, Stories, Horas, Commits, Branches, PRs, Alertas) |
| **Timeline** | Eventos: issue criada, status alterado, worklog, commit, PR aberta/revisada/mergeada, issue concluída; avisos de dados antigos/parciais e limitações ativas das fontes |

### Filtros globais (Sprint · User Stories · Desenvolvedor)
Valem para **todas** as telas acima. Regra de design: o filtro de **pessoa** vale para as *linhas* (tasks, alertas, eventos); a **evidência**
do GitHub de uma Story (branches/PRs/commits) vem sempre do time da Sprint, senão uma PR escrita por outra pessoa sumiria e geraria
falso "Done sem PR". Com "Todas" as Sprints não há Burnup (não existe escopo único). Há testes com duas Sprints provando que nada da
Sprint 4 aparece com a Sprint 5 selecionada (e vice-versa) em Sprint, Agora, Pessoas e Timeline.

## Dados novos coletados
**Jira** (`services/jira.py`): Story Points (campo descoberto por nome em `/rest/api/3/field`; desempate pela estimativa configurada no board;
fixável em `config.json → jira.story_points_field`); dados da **própria Story** (status, responsável, due date, prioridade, pontos, datas);
prioridade; bloqueadores (`issuelinks` "is blocked by" ainda não concluídos); campo `Flagged` + quando foi marcado; eventos do campo
`Sprint` no changelog; nomes originais de status no changelog. Nenhuma chamada nova por issue: tudo sai do changelog que já era buscado
(+1 chamada `/field` por carga; +1 de configuração do board **só** se houver mais de um campo de Story Points).
**GitHub** (`services/github.py`): `requested_reviewers`/`requested_teams` e **reviews reais** (`GET /pulls/{n}/reviews`) — 1 chamada por PR
**aberta ou mergeada** (não por commit, não para PR fechada sem merge). Falha ao ler = estado **"desconhecido"**, nunca "aguardando".

## Regras (todas em `domain/`, testadas)
**Limiares** (único lugar: `config.json → management`; valores padrão): `due_soon_days=2`, `inactive_business_days=2`,
`pr_review_wait_hours=24`, `pr_old_days=5`, `sprint_ending_days=2`, `recent_days=2`. Valor inválido cai no padrão e aparece em Configurações.

* **Prazo**: Sem due date · No prazo · Próximo do prazo (faltam ≤ N dias; o próprio dia conta) · Atrasado (hoje depois do prazo) · Concluído (nunca atrasada).
  A Story sem due date própria usa o prazo mais próximo entre as Subtasks **abertas**, rotulado "(das subtasks)".
* **Estimado × registrado**: estimado e registrado vêm do Jira. **Restante**: se o Jira informa, é "(jira)"; senão, havendo estimativa, é
  `estimado − registrado` (mín. 0) rotulado "(calculado)"; sem nenhum dos dois, **—**. Soma por Story = calculada, com cobertura ("2/3" tasks com estimativa); nunca trata ausente como 0.
* **Story Points**: ausente = **—**/"indisponível"; soma só das Stories que têm pontos, e `sp_missing` diz quantas ficaram de fora.
  "Concluídos" = Stories cujo **status da própria Story no Jira** é Concluída. Em Pessoas, "SP das Stories em que atua" é contexto (uma Story compartilhada conta para cada participante), **não** pontuação individual.
* **Bloqueio**: task aberta que (a) está no status Bloqueada, (b) está *flagged* (impedimento) ou (c) tem link "is blocked by" para issue ainda aberta.
  **Motivo**: só o que o Jira comprova (link); senão "motivo não informado no Jira". Tempo bloqueado: do changelog (status/flag); links não têm data → sem tempo.
* **Inativa**: task **em andamento/análise/teste** cuja última atividade é ≥ N **dias úteis** (seg–sex, sem feriados; sexta→segunda = 1).
  Atividade = atualização da issue no Jira, mudança de status, worklog ou commit que cita a chave **da task**. *Sem commit ≠ sem atividade.*
* **PR**: `rascunho` · `aguardando_revisao` (aberta, não-rascunho, **zero** reviews de outra pessoa que não seja bot) · `comentada` · `mudancas_solicitadas` ·
  `aprovada` · `mergeada` · `fechada` · `desconhecido`. Decisão vigente = último review de cada revisor; `DISMISSED` anula; comentário não desfaz aprovação.

### Alertas (severidade fixa por regra)
| Severidade | Regras |
|---|---|
| 🔴 alta | bloqueada · atrasada · sprint vencida com itens abertos |
| 🟠 média | inativa · PR sem revisão ≥ 24h · PR antiga (≥ 5d) · mudanças solicitadas · sprint terminando · *Done sem evidência GitHub* (task BE/FE) · *Done com commits mas sem PR* · *PR mergeada + subtasks do mesmo lado ainda em andamento* · *Em análise sem PR* · *commit sem Jira Key* |
| 🟡 baixa | PR aguardando revisão (< 24h) · PR só comentada · Done sem GitHub em task sem lado de código (ex.: UXDB) |
| 🔵 info | concluída/mergeada recentemente · PR aberta sem pendência (rascunho/aprovada/desconhecida) |

Anti-falso-positivo (deliberado): regras Jira↔GitHub **desligam** com aviso se o GitHub não carregou; task criada antes da janela de `lookback_days` não é verificável;
commit da *Story* não prova a *Subtask* (regra P0); PR é da Story e respeita o **lado** (`BE`/`FE` pelo código da subtask × `backend`/`frontend` da branch) — uma PR de backend
mergeada não torna "atrasadas" as subtasks de frontend; só entram no "PR mergeada + Jira aberto" subtasks **em andamento** (não as pendentes).

### Tempo em status
Fuso `America/Sao_Paulo`; duração = tempo **decorrido** absoluto (verificado por teste através de uma mudança de horário de verão); **tempo corrido**
(24h/dia, não horário comercial — o Jira não informa expediente). Início do 1º status = criação da issue. Status atual: `agora − entrada`.
Sem transições no histórico = no status atual desde a criação. Histórico incompleto (falha parcial) = **sem tempo** (não um número errado).
Tempo depois de concluída não entra na matriz.

### Burnup
Escopo reconstruído pelos **eventos do campo `Sprint`** do Jira (entrou/saiu em tal dia); task sem evento = presente desde a criação (ou do início da sprint) — a base
de cada task (`events`/`approx`) é mostrada. Saída no **fim** de sprint encerrada = carry-over (não reduz escopo). Concluído = em "Concluída" ao fim do dia (reabertura desconta) e ainda no escopo.
A série vai até hoje (não se projeta escopo futuro constante).

## Limitações conhecidas (não escondidas)
1. **Story Points**: depende de o campo existir no Jira e de a Story estar preenchida; o histórico do *valor* dos pontos não é carregado (Burnup em pontos só reflete entrada/saída de Stories). A "conclusão" em pontos segue o status da Story no Jira, que pode atrasar em relação às subtasks.
2. **Comentários do Jira** não são lidos; motivo de bloqueio só vem de issue links. *Flagged* (impedimento) não traz motivo.
3. **Revisão de PR**: só reviews formais (não comentários soltos da conversa); revisor e o momento "pronta para revisão" não são coletados (PR rascunho→aberta conta a idade desde a criação). Reviews de bots não contam.
4. **Tempo em status** só para Subtasks/tasks avulsas (changelog de Story não é carregado). Calendário corrido; sem feriados/expediente.
5. **Dias úteis** ignoram feriados.
6. Burnup não reflete mudança do valor de pontos nem estimativas ao longo do tempo; concluídas sem data no Jira ficam fora do "concluído" (listadas).
7. Reviews = N chamadas (1 por PR aberta/mergeada na janela); não há endpoint agregado simples. Cache existente (TTL GitHub 30 min) amortiza.
8. `lookback_days` (90) limita o que o GitHub carrega; tasks mais antigas que isso não têm "Done sem evidência" avaliado.
9. A página Pessoas mostra números de trabalho (horas/commits/SP) como **contexto**; não existe e não deve existir ranking, score ou comparação de produtividade.

## Validação real (APIs de verdade)
`tools/validate_real_apis.py` ganhou duas verificações **somente leitura**: **t9** (campos do MVP no Jira: catálogo de campos, Story Points em Stories/Subtasks, `Flagged`,
`issuelinks`, `duedate`, `priority`, eventos `Sprint`/`Flagged` no changelog, status reais) e **t10** (reviews de PR: chaves da listagem, estados e formato de `/pulls/{n}/reviews`).
O t8 (contagem de chamadas) já exercita o serviço real. Rode na sua máquina (as credenciais ficam no seu `.env`; nada é enviado):
```bash
uv run python tools/validate_real_apis.py --only t9,t10        # só os campos novos
uv run python tools/validate_real_apis.py --allow-jql-post     # tudo, incluindo o teste de chamadas (libera só POST /search/jql)
```
A saída (`tools/validation_output/results.json`) passa por um redator de segredos. Cada campo ausente vira "indisponível" na UI, nunca um valor inventado.

## Probe de critérios de aceite no Jira (US-03.4)

O script `tools/probe_acceptance_criteria.py` consulta até 20 issues usando somente requisições GET e grava um relatório sanitizado em `tools/validation_output/acceptance_criteria.json`. A chave original da issue, a descrição, os nomes de pessoas, os e-mails e os tokens não são gravados no relatório.

Execução utilizada:

```powershell
uv run python tools/probe_acceptance_criteria.py --jql "project = SCRUM ORDER BY created DESC" --max 20
```

Resultado informado em 27/11/2026: 20 issues analisadas; `sem_secao=20`, `secao_vazia=0`, `ok=0`, `ok_com_itens_invalidos=0` e `falha_api=0`. Nenhuma das 20 descrições continha a seção formal “Critérios de aceite”.

Esse resultado não demonstra falha do parser: não havia critérios estruturados para ele localizar e comparar. Também não permite calcular precisão ou cobertura. Orientações de implementação (“como fazer”) podem continuar na descrição, mas devem ficar separadas dos critérios que definem o resultado esperado.

Template recomendado para adoção no Jira:

```markdown
## Critérios de aceite
- Dado [contexto]
  Quando [ação]
  Então [resultado esperado]

## Orientações de implementação
- [Como fazer, restrições técnicas ou observações]
```

A medição deve ser repetida quando as issues passarem a usar esse formato.

## Regressões e comparação da baseline histórica

A referência Git identificada é `8412ce8` (`chore: Freeze the MVP baseline after functional, automated, and real API validation.`). Foi feita uma comparação AST dos arquivos `tests/**/*.py` desse commit com `a812380`:

- Baseline `8412ce8`: 332 funções `test_*`; 607 nós `assert` dentro das funções de teste (608 nós `assert` no total dos arquivos de teste).
- Estado `a812380`: 372 funções `test_*`; 712 nós `assert` dentro das funções de teste (713 no total).
- Os corpos AST de todas as 332 funções `test_*` da baseline são idênticos nos dois commits; nenhuma função original foi removida ou alterada. Foram acrescentadas 40 funções de teste e 105 nós `assert` dentro de funções de teste.

**Ressalva de rastreabilidade:** o `docs/MVP_STATUS.md` existente dentro do próprio commit `8412ce8` registra “224 testes”, mas a árvore de código desse mesmo commit contém 332 funções `test_*` e 607 nós `assert` dentro dessas funções. Não foi encontrado manifesto/lista que explique como o número 224 foi calculado. Assim, a preservação estrutural de toda a suíte presente em `8412ce8` está comprovada; não se afirma uma correspondência literal “224/224” porque a métrica histórica não é reproduzível a partir do snapshot.

A suíte atual passou com 440 testes e 85% de cobertura em Python 3.12.16 e 3.13.18. As regras P0 continuam cobertas, incluindo Commit → Subtask, Sprint própria da Subtask, Jira Key oficial, `on_main` × `delivered_via_pr`, cache (`clear()` ≠ `reset()`) e payload inesperado.

## Roadmap além da baseline atual

O roadmap descrito em versões anteriores deste arquivo foi superado. Consulte [`DOCUMENTO_GERAL.md`](../DOCUMENTO_GERAL.md) e `docs/roadmap/` para as fases atuais do Vulpeswork. A direção aprovada é manter temporariamente a aplicação independente em Streamlit e migrar gradualmente para React funcionalidades, lógica e gráficos úteis. Este documento registra a implementação analítica herdada e não substitui a decisão de produto nem o roadmap; a sequência e a priorização técnica da migração são planejadas nas fases correspondentes.


### Evidências complementares — 27/11/2026 (registro histórico)

- Python 3.12 e 3.13: instalação limpa, Ruff, mypy, pytest (440 aprovados, 85% de cobertura) e pip-audit aprovados.
- Docker Compose: imagem construída, container iniciado, usuário não-root 10001:10001 e healthcheck HTTP 200.
- Gitleaks: varredura histórica de 4 commits e aproximadamente 3,43 MB concluída sem achados, exit code 0.
- Dez fingerprints Sourcegraph registrados individualmente em `.gitleaksignore`, após confirmação do mantenedor de que são fictícios.
- `.env` permanece ignorado e não rastreado pelo Git.
- Naquela data, a comparação da baseline ainda não havia sido realizada e a execução remota da branch ainda não estava disponível; ambas foram tratadas nas evidências complementares de 28/11/2026.

## Revalidação do workspace recebido nesta execução — 27/11/2026

Esta seção registra uma nova execução independente, posterior às evidências herdadas acima. O pacote chegou como ZIP, mas continha metadados `.git` funcionais; portanto, foi possível inspecionar o histórico e trabalhar sobre a branch existente, sem criar histórico artificial.

### Identificação Git e comparação histórica

- `git rev-parse --is-inside-work-tree`: `true`. Repositório não raso (`git rev-parse --is-shallow-repository`: `false`), com 6 commits alcançáveis nas refs locais e nenhum objeto inalcançável reportado por `git fsck --full --no-reflogs --unreachable`.
- Branch atual: `chore/phase-0-stabilization`, HEAD `a812380` (`chore(phase-0): record validation progress and update current documentation`), um commit à frente da `main`/`origin/main` local (`40dddf4`). `origin/HEAD` aponta para `origin/main`; remote `origin` configurado como `https://github.com/C1dneve/Vulpes_Work`.
- `git fetch --prune origin` foi tentado sem credenciais, mas não conseguiu resolver `github.com` (DNS). As refs locais não foram atualizadas e não se afirma que representam o estado remoto mais recente.
- Após a extração do ZIP, `git status` listou diversos arquivos como modificados por diferenças de metadados da árvore extraída. A comparação de conteúdo (`git diff`) mostrou somente `.gitleaksignore` com diferença de finais de linha CRLF/LF; os demais arquivos rastreados não apresentaram diferenças de conteúdo. Nenhuma alteração de código preexistente foi descartada ou incluída neste registro.
- O histórico alcançável não contém o commit de referência das 224 asserções originais. Comparação auxiliar reproduzida com `pytest --collect-only`: o commit raiz disponível `8412ce8` coleta 375 node IDs com as mesmas cinco exclusões de interface; a suíte atual coleta 413, preservando os 375 IDs e acrescentando 38. Essa comparação é útil, mas **não** identifica nem comprova a equivalência da baseline original de 224 asserções.

### Verificações reexecutadas

| Verificação | Resultado nesta execução |
|---|---|
| Ambiente | Python 3.13.5; uv 0.10.0. Python 3.12 não está instalado neste ambiente. O workflow fixa uv 0.13.9. |
| `uv sync --frozen --all-groups` | **Bloqueado** por timeout de rede ao baixar `protobuf==6.33.6` de `files.pythonhosted.org`. Nenhuma dependência ou lockfile foi alterado. |
| `python -m compileall -q .` | **Aprovado**, exit code 0. |
| `pytest -q --cov --cov-report=term-missing` | **Bloqueado na coleta**: os cinco módulos de interface (`test_app_smoke.py`, `test_mvp_app.py`, `test_people_view.py`, `test_timeline_view.py`, `test_ui_components.py`) não importam porque `streamlit` não está instalado. |
| Suíte reduzida com as mesmas cinco exclusões | **413 aprovados**, 85% de cobertura, em 4,00 s. Não equivale à suíte completa. |
| Comparação de node IDs `8412ce8` × HEAD | **375/375 IDs compartilhados**; 38 IDs adicionais na suíte atual. Comparação auxiliar, não substitui a referência de 224 asserções. |
| Ruff, mypy e `pip-audit` | **Não executados**: executáveis ausentes; sincronização de dependências bloqueada. |
| Docker/Compose | **Não executado**: Docker/Compose não estão instalados/disponíveis neste ambiente. |
| Gitleaks no histórico completo | **Não executado**: binário ausente. A varredura heurística local não substitui Gitleaks. A evidência herdada de execução local em 4 commits não comprova nova varredura dos 6 commits alcançáveis deste workspace. |
| GitHub Actions / matriz Python 3.12 e 3.13 | Workflow local configurado, mas **não revalidado remotamente**. A execução #14 anteriormente reportada falhou no job Gitleaks; os logs não foram consultados nesta execução. |
| Dockerfile/Compose, YAML e TOML | Sintaxe YAML dos workflows/Compose/Dependabot e TOML do `pyproject.toml` validada por parser local; isso não substitui build nem execução Docker. |
| Fronteira do domínio | Varredura AST local não encontrou imports proibidos de UI, aplicação, serviços ou persistência dentro de `domain/`. |

### Artefatos e dados sensíveis

- `.env` e `.streamlit/secrets.toml` não estão presentes; `.env.example` é o único arquivo de ambiente versionado.
- `.coverage`, `Vulpes_Hub-revisao.patch`, `tools/validation_output/results.json` e `tools/validation_output/console.log` estão ignorados pelo Git e não foram adicionados ao commit. O `.coverage` original foi restaurado após a execução de testes; os resultados/logs operacionais contêm identificadores de issues e endereços de e-mail e devem permanecer fora de pacotes compartilhados.
- A cópia local do patch é byte a byte igual ao blob histórico de `0bd09a9`; o commit `a812380` removeu o patch do conjunto rastreado. O patch altera 14 arquivos de documentação/configuração/assets e não contém alterações de testes ou código de runtime; não foi reaplicado.
- A inspeção heurística não exibiu valores de credenciais. Ela identificou padrões de token sintéticos usados pelo teste de redação em `tests/test_logging_config.py`; isso não é uma execução de Gitleaks nem prova de ausência de segredos no histórico.

### Estado após a revalidação

Naquela reexecução de 27/11/2026, permaneciam bloqueadas a instalação limpa, a suíte completa, Python 3.12, Ruff, mypy, `pip-audit`, Docker, CI remoto, Gitleaks local e a comparação da baseline. Essas pendências foram tratadas nas evidências do mantenedor em 28/11/2026, resumidas na seção de estado consolidado no início deste documento. ADRs 001–013 continuam aceitas; ADR-014 permanece pendente e não bloqueia esta fase; ADRs 015/017 são propostas e ADR-016 permanece pendente para a Fase 3. Nenhuma API real de Jira/GitHub foi chamada naquela reexecução.


## Revalidação complementar do mantenedor — 28/11/2026 (antes da publicação da branch)

### Ambiente e qualidade local

- Windows PowerShell; `uv` instalou CPython 3.12.16 e 3.13.18.
- Em cada versão: `uv sync --frozen --all-groups`, `uv run --frozen ruff check .`, `uv run --frozen mypy domain application contracts`, `uv run --frozen pytest -q --cov --cov-report=term-missing` e `uv run --frozen pip-audit`.
- Resultado em Python 3.12.16: Ruff aprovado; mypy sem problemas em 20 arquivos; 440 testes aprovados; cobertura total 85%; pip-audit sem vulnerabilidades conhecidas.
- Resultado em Python 3.13.18: Ruff aprovado; mypy sem problemas em 20 arquivos; 440 testes aprovados; cobertura total 85%; pip-audit sem vulnerabilidades conhecidas.

### Docker

- `docker compose config`: aprovado.
- `docker compose up --build -d`: imagem construída e container iniciado.
- `docker compose ps` / inspect: estado `healthy`.
- Processo dentro do container: UID 10001, GID 10001.
- `Invoke-WebRequest http://localhost:8501/_stcore/health`: HTTP 200.
- `docker compose down`: executado; container e rede removidos.

### Gitleaks e histórico

- Gitleaks 8.30.1. O comando `gitleaks git --log-opts="--all" --redact .` terminou sem achados.
- O comando exato configurado no workflow também foi executado: `gitleaks detect --source . --log-opts="--all" --redact --exit-code 1`; terminou sem achados, examinando 5 commits e aproximadamente 3.621.229 bytes.
- `git rev-parse --is-shallow-repository` retornou `false`; `git rev-list --all --count` retornou 6 commits alcançáveis, dos quais 5 não são merge commits. A saída de Gitleaks reporta 5 commits com alterações examináveis; o merge commit não acrescenta um patch próprio.

### Situação imediatamente anterior ao push — registro histórico

- `git fetch --all --tags --prune` terminou sem erro. `origin/main` apontava para `40dddf4`.
- Naquele momento, a branch `chore/phase-0-stabilization` ainda era local; a CI do HEAD `a812380` não estava disponível.
- Essa situação foi superada: o mantenedor publicou a branch, informou HEAD `1b90b1b` sincronizado com `origin/chore/phase-0-stabilization` e forneceu captura com três checks remotos aprovados.

### Working tree antes desta revisão

- `core.autocrlf=true`. O mantenedor informou `git status --short --branch` limpo e sem arquivos staged; `git diff` não apresentou diferenças antes desta revisão.
- Esta revisão altera textos e arquivos de identidade/documentação. Ao aplicar o pacote, revisar o diff e preparar somente os caminhos listados na entrega; não usar `git add -A`.

## Revisão final para encerramento — 28/11/2026

- O commit reportado pelo mantenedor é `1b90b1b` (`feat(phase-0): implements container docker and application and contracts routes, and audit the project`), sincronizado com `origin/chore/phase-0-stabilization`. Não foi realizada reescrita do histórico nem alteração desse commit.
- A captura fornecida mostra 3 checks verdes: qualidade/dependências Python 3.12, qualidade/dependências Python 3.13 e varredura de segredos no histórico Git. Como SHA e URL de execução não aparecem na captura, a evidência é atribuída ao mantenedor e não a uma consulta independente da API do GitHub.
- A revalidação local em 28/11/2026 aprovou 440 testes (85% de cobertura), Ruff, mypy e `pip-audit` em Python 3.12.16 e 3.13.18. Docker: container saudável, UID/GID 10001:10001 e healthcheck HTTP 200. Gitleaks 8.30.1: 5 commits com alterações examinados, sem achados, tanto no modo `git` quanto no comando `detect` do workflow.
- A comparação histórica preserva os 332 corpos de funções `test_*` presentes em `8412ce8`; a nota “224 testes” que consta no status daquele snapshot não pode ser mapeada a um manifesto verificável e permanece registrada como divergência histórica.
- **Correção de proveniência em 29/11/2026:** a afirmação anterior de que o Prompt Mestre da Fase 0 havia sido removido do repositório não correspondia ao HEAD da `main`: `git ls-files` confirmou que o arquivo continuava rastreado. O ZIP de preparação recebido em 30/11/2026 ainda contém esse artefato histórico; ele não é instrução vigente e não foi removido nesta preparação. Os padrões `docs/prompts/` e `PROMPT_*.md` continuam ignorados pelo Git e pelo Docker; o Prompt Mestre da Fase 1 é incluído no ZIP de preparação, sem forçar sua inclusão no versionamento.
- Textos ativos da interface, onboarding, ferramentas e docstrings foram alinhados à identidade **Vulpes Work**. O slug técnico `vulpes-hub` em `pyproject.toml` não foi alterado porque a documentação anterior permitia preservar slugs históricos até migração segura. Referências em documentos históricos também foram preservadas como histórico.
- **Estado atualizado em 29/11/2026:** o commit `chore(phase-0): stabilize baseline and align project docs` (`669380d`) foi integrado à `main` pelo merge `9ee3963`. A pendência de commit registrada nas notas anteriores está superada; a Fase 0 não deve ser reaberta sem nova evidência concreta.
- **Atualização de versionamento em 17/12/2026:** a regra compartilhada vigente para prompts locais é `/docs/prompts/`; a regra genérica `PROMPT_*.md` não faz parte do `.gitignore`/`.dockerignore` atual. A observação acima sobre padrões antigos descreve o snapshot histórico daquele registro, não a configuração vigente após a preparação para M1.
