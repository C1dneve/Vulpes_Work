# Relatório de execução — Pré-Fase 1 Vulpeswork V1.2

- **Data:** 08/12/2026.
- **Entrada:** `Vulpes_Work(1).zip` e texto de execução Pré-Fase 1 fornecido pelo mantenedor.
- **Branch de trabalho:** `chore/pre-phase-1-cleanup`.
- **Base local usada:** referência `origin/main` armazenada no ZIP (`35db070`); refs remotas não puderam ser atualizadas por falha de DNS.
- **Escopo:** saneamento de arquivos, configuração local, documentação V1.2, especificação futura e validações preparatórias.
- **Resultado:** pacote local organizado e documentado para revisão humana; **não apto ainda para iniciar M1/Fase 1**, pelas pendências de validação e aprovação indicadas neste relatório.

## 1. Resumo executivo

A Pré-Fase 1 foi executada dentro dos limites autorizados. O repositório foi inspecionado antes de alterações; o histórico Git foi preservado; foi criada uma branch específica; a configuração real do Analytics foi retirada do índice sem apagar a cópia local; `AGENTS.md` foi criado e excluído somente por `.git/info/exclude`; os diretórios históricos `docs/fase-0/` e `docs/archive/` permaneceram na máquina e foram ignorados; os oito serviços Compose foram mantidos.

A documentação ativa V1.2 foi consolidada com as decisões já aprovadas. Foi criada a especificação técnica de Fase 1, o threat model e a descrição dos oito milestones, sem implementar os recursos descritos. O inventário contém 257 caminhos classificados: 249 a versionar, 2 artefatos locais e 6 arquivos históricos a arquivar localmente. Nenhum arquivo foi classificado para remoção nesta rodada.

As validações sem dependências externas passaram: `uv lock --check` para API e Analytics, compilação sintática Python, JSON, parsing YAML e `git diff --check`. Não foi possível instalar dependências ou executar testes/builds completos por indisponibilidade DNS/cache; Docker e Gitleaks não estão instalados neste ambiente. Portanto, a documentação e o saneamento avançaram, mas a prontidão de execução ainda precisa ser confirmada no ambiente do mantenedor/CI.

## 2. Estado Git, preservação e publicação

### 2.1 Estado inicial encontrado no ZIP

| Item | Valor observado |
|---|---|
| Branch | `chore/phase-0-restructure` |
| HEAD inicial | `2510283e0acd4bfe606614cb6083f42460e20638` (`docs(pre-phase-1): consolidate corrective governance decisions`) |
| `origin/chore/phase-0-restructure` empacotada | `708d09e...` |
| `origin/main` empacotada | `35db070...` |
| `main` local empacotada | `9ee3963...` |
| Arquivos rastreados no snapshot inicial | 246 |
| Working tree inicial | limpa |

Os hashes descritos no texto de execução fornecido eram apenas referências esperadas e foram substituídos pelos valores efetivamente observados no ZIP.

### 2.2 Reconciliação não destrutiva

1. Criada a referência local de segurança `backup/pre-phase-1-before-cleanup-20261208`, apontando para o HEAD inicial da branch anterior.
2. Criada a branch `chore/pre-phase-1-cleanup` a partir da referência empacotada `origin/main` (`35db070`).
3. Integrada a branch `chore/phase-0-restructure` com merge local `--no-ff`, sem conflitos.
4. Commit de integração: `55cbb73` — `Merge branch 'chore/phase-0-restructure' into chore/pre-phase-1-cleanup`.
5. A branch `chore/phase-0-restructure`, a `main` local e os commits existentes foram preservados.

Foi tentado `git fetch origin`; a operação falhou porque o ambiente não conseguiu resolver `github.com`. Assim, `origin/*` são referências empacotadas e potencialmente desatualizadas. A branch estava `ahead 4` de `origin/main` imediatamente após a integração local, conforme essas referências armazenadas. Isso não confirma a situação atual do GitHub.

**Publicação:** não houve push, Pull Request, merge na `main` nem reescrita de histórico. O histórico do arquivo `apps/analytics-legacy/config.json` permanece em commits anteriores; esta preparação não realizou expurgo nem reescrita desses commits. Antes de qualquer publicação, o mantenedor deve decidir se os mapeamentos históricos de usuários/organização exigem tratamento adicional no histórico remoto.

## 3. Saneamento de arquivos e configurações locais

### 3.1 Classificação e inventário

O documento [`operations/inventario-arquivos-pre-fase-1-v1.2.md`](operations/inventario-arquivos-pre-fase-1-v1.2.md) registra caminho, finalidade, situação observada, classificação, justificativa e impacto para 257 arquivos/caminhos:

| Classificação | Quantidade |
|---|---:|
| VERSIONAR | 249 |
| LOCAL | 2 |
| ARQUIVAR LOCALMENTE | 6 |
| REMOVER | 0 |

Nenhum fonte funcional, teste, migration, lockfile, Dockerfile, workflow ou documento normativo ativo foi removido. Não foi feita limpeza indiscriminada por extensão ou nome.

### 3.2 Documentos históricos e AGENTS.md

- `docs/fase-0/`: preservado localmente; 5 arquivos; ignorado pelo `.gitignore`.
- `docs/archive/`: preservado localmente; 1 arquivo; ignorado pelo `.gitignore`.
- `AGENTS.md`: criado na raiz (9.531 bytes na verificação); contém identidade do produto, arquitetura, estrutura, módulos, comandos, documentação normativa, decisões aprovadas, regras de segurança e limites de escopo.
- `AGENTS.md` foi adicionado a `.git/info/exclude`, não ao `.gitignore` compartilhado. `git check-ignore -v AGENTS.md` confirmou a regra local.

### 3.3 Analytics: configuração real e template

- `apps/analytics-legacy/config.json` continua fisicamente presente na cópia local e foi removido do índice Git com `git rm --cached`.
- `.gitignore` agora ignora `apps/analytics-legacy/config.json`.
- Criado `apps/analytics-legacy/config.example.json` com a mesma estrutura superior e tipos/configurações neutras; o `dev_mapping` real foi substituído por objeto vazio e valores particulares não foram copiados.
- `compose.yaml` monta a configuração local como somente leitura e com `create_host_path: false`; foi removido o bind mount redundante de `.env`, que já é disponibilizado pelo `env_file` do Compose.
- `settings.py` já trata `FileNotFoundError` com defaults e aviso claro de ausência de configuração; não foi necessário alterar código funcional.
- JSON real e template passaram na validação sintática. A comparação confirmou as mesmas chaves de topo; o mapeamento real de oito usuários não foi transportado ao exemplo.

Atenção: o conteúdo antigo de `config.json` continua no histórico preservado. A retirada do arquivo do índice evita nova publicação na árvore da branch, mas não remove o blob dos commits anteriores.

### 3.4 Ignore de build e Compose

- `.dockerignore`: agora exclui `AGENTS.md`, configuração real do Analytics e `docs/archive/`, mantendo também as exclusões anteriores de `.env`, ambientes virtuais, caches, `node_modules`, builds, logs e `docs/fase-0/`.
- `.gitignore`: adicionada regra da configuração real do Analytics; regras históricas existentes preservadas.
- `compose.yaml`: oito serviços mantidos (`app`, `db`, `migrate`, `clamav`, `api`, `worker`, `backup`, `web`); healthchecks, redes, dependências, portas e volumes declarados não foram removidos.
- Não foi executado `docker system prune` nem removido qualquer volume.

Os quatro nomes de volumes referenciados no Compose são `vulpes_work_db`, `vulpes_work_uploads`, `clamav_db` e `vulpes_work_backups`. Como Docker CLI/daemon não estavam disponíveis, não foi possível inspecionar ownership/runtime nem confirmar a existência dos volumes. Nenhum foi apagado.

## 4. Documentação normativa consolidada

Foram revisados/atualizados:

- `docs/DOCUMENTO_GERAL.md`;
- `docs/decisions/registro-decisoes-produto-v1.2.md`;
- `docs/architecture/modelo-dominio-alvo-v1.2.md`;
- `docs/architecture/matriz-permissoes-v1.2.md`;
- `docs/architecture/fluxos-governanca-v1.2.md`;
- `docs/architecture/integracoes-e-fronteiras-v1.2.md`;
- `docs/roadmap/backlog-fase-1-v1.2.md`;
- `docs/roadmap/fases-e-marcos-v1.2.md`;
- `docs/README.md` e `README.md`.

A consolidação registra como aprovadas, sem reabrir decisões:

- D-01/D-02: destinatário da titularidade já é membro ativo e precisa aceitar formalmente;
- D-03: ausência de PO obrigatório depois da ativação tem estado próprio; trabalho já autorizado continua; ações dependentes de PO são bloqueadas, sem confundir com `governance_limited`;
- D-05: Modo Solo não concede permissões adicionais nem altera o papel formal;
- D-06: Guest com permissões individuais e deny-by-default, conforme matriz aprovada;
- D-07: arquivamento, exclusão lógica e restauração na Fase 1; sem purga automática;
- D-08: política de recuperação excepcional de Master aprovada, com parâmetros de inatividade/espera/verificação ainda pendentes;
- D-15: PO zero ou um quando opcional; exatamente um quando obrigatório e governança válida;
- D-16: convite válido por sete dias, token de uso único, revogação, reenvio com novo token, rate limiting, aceite e verificação de e-mail; recuperação de conta e login por e-mail/senha e Google;
- D-17: projeto pode ser criado/ativado sem Jira; gestão de tickets exige associação válida.

O domínio-alvo documenta `Project` como fronteira primária, `Community` 1:1 com `Project` e `Team` pertencente diretamente ao projeto. A baseline ORM atual ainda usa `Organization`/tenant; essa migração está documentada, não implementada.

## 5. Especificação técnica, threat model e milestones

Foram criados:

- [`architecture/especificacao-tecnica-fase-1-v1.2.md`](architecture/especificacao-tecnica-fase-1-v1.2.md) — arquitetura Modular Monolith/MVC adaptado/feature-oriented, módulos e contratos, entidades, cardinalidades, constraints, identidade/autenticação, autorização, isolamento, armazenamento/cache/jobs, APIs conceituais, migrações e estratégia de transição da baseline `Organization` para `Project`, critérios de aceite e testes.
- [`architecture/threat-model-fase-1-v1.2.md`](architecture/threat-model-fase-1-v1.2.md) — 22 ameaças com cenário, impacto, probabilidade, mitigação e teste de validação.
- [`roadmap/milestones-fase-1-v1.2.md`](roadmap/milestones-fase-1-v1.2.md) — oito milestones detalhados: M1 identidade/autenticação; M2 projetos/titularidade/comunidade; M3 memberships/papéis/convites; M4 transferências/governança; M5 times/permissões; M6 ciclo de vida; M7 segurança/isolamento/auditoria; M8 seleção/troca no frontend.

A especificação alerta para o risco técnico da migration atual `0001_phase1_initial.py`, que importa dinamicamente o registry ORM e chama `Base.metadata.create_all()`. Antes de trocar os models na Fase 1, será necessário congelar a definição do schema legado e provar equivalência, mantendo IDs/relações Alembic. Não foi modificada nenhuma migration.

A alternativa híbrida de autorização de aplicação + RLS + FKs compostas é uma **recomendação técnica para ADR**, não uma decisão de produto aprovada nem prova de proteção ativa. A spike `spikes/rls/` continua isolada; a estratégia final exige aprovação do mantenedor e teste de integração no runtime.

## 6. Dependências, CI e infraestrutura

- Analytics: `pyproject.toml` + `uv.lock` próprios.
- API/worker: `pyproject.toml` + `uv.lock` próprios.
- Web: `package.json` + `package-lock.json`.
- Não foi recriado `requirements.txt` nem criado lockfile artificial centralizado.
- O workflow `.github/workflows/ci.yml` foi inspecionado; contempla Analytics (Ruff, mypy, pytest/cobertura, pip-audit), API/worker (pytest, compileall, imports e Alembic heads), Web (npm ci/build) e Gitleaks no histórico completo. O arquivo não foi alterado.
- Dockerfiles, oito serviços Compose, configurações de healthcheck, redes e volumes declarados foram mantidos.

O parsing YAML de `compose.yaml` e `.github/workflows/ci.yml` passou com PyYAML. Isso valida sintaxe YAML, não substitui `docker compose config`, builds nem teste operacional.

## 7. Resultado das validações

| Comando/checagem | Componente | Resultado | Evidência/limitação |
|---|---|---|---|
| `git diff --check` | Git/whitespace | **PASSOU** | Sem erros de whitespace no diff final observado antes dos commits de checkpoint. |
| `uv lock --check` | Analytics | **PASSOU** | Lockfile consistente; 76 pacotes resolvidos. |
| `uv lock --check` | API | **PASSOU** | Lockfile consistente; 53 pacotes resolvidos. |
| `python -m json.tool ...config.example.json` | Analytics | **PASSOU** | Template JSON válido. |
| `python -m json.tool ...config.json` | Analytics local | **PASSOU** | Arquivo real preservado e JSON válido; não rastreado. |
| Comparação de estrutura real/template | Analytics | **PASSOU COM EXCEÇÃO INTENCIONAL** | Mesmas chaves de topo; `dev_mapping` vazio no exemplo para não expor mapeamentos reais. |
| `python -m compileall ...` | API e testes API | **PASSOU** | Compilação sintática sem imports/dependências de runtime. |
| `python -m compileall ...` | Analytics e testes Analytics | **PASSOU** | Compilação sintática sem executar testes. |
| Parsing YAML via PyYAML | Compose e CI | **PASSOU** | Os dois arquivos foram parseados; não é validação do Docker Compose. |
| `git check-ignore -v` | AGENTS/config/histórico | **PASSOU** | AGENTS via `.git/info/exclude`; config e históricos via `.gitignore`. |
| `git ls-files --error-unmatch apps/analytics-legacy/config.json` | Git | **PASSOU** | Código de saída 1: arquivo não está no índice após `git rm --cached`. |
| `uv sync --frozen --all-groups` | Analytics/API | **NÃO CONCLUÍDO** | Download de dependência bloqueado por falha DNS para `files.pythonhosted.org`; API também excedeu o tempo de tentativas. |
| `pytest`, Ruff, mypy, pip-audit e Alembic runtime | Python | **NÃO EXECUTADOS** | Dependências não puderam ser instaladas no ambiente devido à indisponibilidade de rede; `uv lock --check` e `compileall` não substituem esses testes. |
| `npm ci --offline` | Web | **FALHOU POR CACHE AUSENTE** | Dependência `yallist@3.1.1` não está no cache local; instalação com rede não foi possível. |
| `npm run build` | Web | **NÃO EXECUTADO** | `node_modules` não pôde ser instalado sem rede. |
| `docker compose config/build` e testes dos serviços | Infraestrutura | **NÃO EXECUTADOS** | Docker CLI/daemon indisponíveis. |
| Inspeção e remoção dos volumes autorizados | Docker volumes | **NÃO EXECUTADAS** | Sem Docker, não foi possível validar existência/ownership. Nenhum volume foi removido. |
| `gitleaks detect --log-opts="--all"` | Segredos/histórico | **NÃO EXECUTADO** | Executável Gitleaks ausente no ambiente. O workflow permanece configurado; não equivale a resultado executado. |
| `git fetch origin` | Sincronização | **FALHOU** | DNS não resolveu `github.com`; refs empacotadas podem estar desatualizadas. |

As validações que não puderam ser executadas devem ser repetidas em ambiente com rede e Docker antes de considerar a prontidão operacional concluída. Não foram removidos testes, dependências ou funcionalidades para obter resultados artificiais.

## 8. Arquivos e alterações funcionais

Alterações de configuração/preparação:

- `.gitignore`, `.dockerignore`, `compose.yaml`;
- desindexação de `apps/analytics-legacy/config.json`, preservando a cópia local;
- criação de `apps/analytics-legacy/config.example.json`;
- criação de `AGENTS.md` local e regra local de exclusão.

Alterações documentais:

- documentos normativos V1.2 listados na seção 4;
- especificação técnica, threat model, milestones, inventário, setup local, guia Docker e README.

**Não houve implementação funcional da Fase 1.** Não foram alterados models ORM, migrations de negócio, tabelas, constraints, endpoints funcionais, regras executáveis de autorização, telas React, fluxos de tarefa, autenticação, memberships, convites ou seleção de projetos. A alteração operacional no Compose limita-se ao bind da configuração Analytics local e remoção do mount duplicado de `.env`.

## 9. Situação final Git e publicação

- Branch: `chore/pre-phase-1-cleanup`.
- Commit de integração da preparação anterior: `55cbb73`.
- Commits temáticos desta execução:
  - `cb4a7f1` — `chore: isolate local analytics configuration`.
  - `4ba8489` — `docs: consolidate approved v1.2 product decisions`.
  - `9fdc1dd` — `docs: specify phase one architecture and security milestones`.
  - `fb0a226` — primeiro registro do relatório de execução.
  - O commit de atualização final deste relatório é o último commit da branch; confira seu hash com `git log -1 --format=%H` após abrir o pacote, pois um commit não pode armazenar o próprio hash em seu conteúdo.
- As branches `chore/phase-0-restructure` e `main` locais e a referência `backup/pre-phase-1-before-cleanup-20261208` foram preservadas.
- Antes do primeiro commit de relatório, o HEAD era `9fdc1dd`; `origin/main` é somente a referência local empacotada. Não foi possível atualizar refs por DNS.
- Nenhum push, PR, merge na `main`, reset destrutivo ou force push foi executado.
- Após os commits locais, a working tree fica limpa; `AGENTS.md`, `config.json` real e docs históricos permanecem apenas na cópia local ignorada.

Para publicação futura, primeiro atualizar refs com `git fetch origin` em ambiente conectado, comparar novamente a branch com a `main` atual e revisar commits/diff. Procedimento sugerido (não executado):

```bash
git switch chore/pre-phase-1-cleanup
git fetch origin
git status -sb
git log --oneline --graph --decorate origin/main..HEAD
git diff --stat origin/main...HEAD
git diff --check
gitleaks detect --source . --log-opts="--all" --redact --exit-code 1
```

Depois de conferir a saída, confirmar que a branch não ficou divergente de uma `main` atualizada, revisar o histórico do `config.json` e obter a aprovação do mantenedor, a publicação poderá ser feita com `git push -u origin chore/pre-phase-1-cleanup`; em seguida, abrir um Pull Request para `main` no GitHub. O push e o PR não foram executados nem autorizados nesta preparação.

## 10. Pendências e gates antes da Fase 1

1. Executar instalação/reprodução completa (`uv sync`, `npm ci`) num ambiente com acesso aos registries; rodar suites, lint, typecheck, imports, builds e migrations.
2. Executar `docker compose config`, builds e testes dos oito serviços em ambiente com Docker; inspecionar os quatro volumes nomeados e decidir sobre descarte somente após confirmar propriedade.
3. Executar Gitleaks sobre o histórico completo e avaliar separadamente a presença de mapeamentos particulares no blob histórico de `config.json`.
4. Atualizar referências Git a partir do GitHub e reconciliar a branch com a `main` real; a cópia empacotada não garante sincronização atual.
5. O mantenedor deve revisar/aprovar o pacote documental e a especificação técnica da Fase 1. Em particular, isolamento/RLS, modelo de sessão, migração do schema legado e estratégia Alembic são recomendações/decisões técnicas que exigem aprovação explícita.
6. Fechar os parâmetros D-08 (inatividade, janela de espera e verificação reforçada) antes de implementar/expor a recuperação excepcional de Master.
7. Nenhum marco M1–M8 pode começar sem autorização explícita do mantenedor.

## 11. Parecer de prontidão

**Parecer: NÃO APTO PARA INICIAR FASE 1.**

A branch está preparada para revisão documental e saneamento, mas a Fase 1 não deve começar ainda. O parecer é motivado por validações incompletas (dependências, testes, frontend, Docker e Gitleaks), referências remotas não atualizadas e aprovação humana da especificação ainda pendente. Isso não significa que a execução documental tenha falhado: as alterações autorizadas foram realizadas e as limitações estão registradas com evidência.

**Confirmação de escopo:** a Pré-Fase 1 encerra nesta preparação para revisão; não iniciou M1 nem qualquer implementação funcional da Fase 1.
