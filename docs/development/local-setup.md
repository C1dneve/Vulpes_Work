# Desenvolvimento local

## Analytics legado (Streamlit)

```bash
cd apps/analytics-legacy
uv lock --check
uv sync --frozen --all-groups
uv run --frozen streamlit run app.py
uv run --frozen pytest ../../tests/analytics -q
```

O Analytics é um projeto uv independente, com `pyproject.toml` e `uv.lock` próprios. No ambiente Windows informado pelo mantenedor, `uv sync --frozen --all-groups` instalou 75 pacotes e a suíte completa passou: **440 testes aprovados**, sem exclusões. O pytest reportou 1.605 `DeprecationWarning` relacionados principalmente a `pandas.Timedelta`/unidade genérica de `numpy.timedelta64`; não causaram falha. Esses avisos devem ser tratados em manutenção, sem alterar cálculos nesta reestruturação.

## API e worker

```bash
cd apps/api
uv lock --check
uv sync --frozen --all-groups
uv run --frozen pytest ../../tests/api -q
uv run --frozen alembic -c alembic.ini heads
uv run --frozen alembic -c alembic.ini history
```

O mantenedor confirmou `uv lock --check`, `uv sync --frozen --all-groups` e a suíte completa **32/32 testes aprovados**. Alembic reconheceu `0002_evidence_retention` como head e exibiu o histórico de duas revisions. A verificação estrita dos bits POSIX (`0600`/`0700`) permanece em POSIX/Linux; no Windows, o teste valida criação e isolamento do caminho sem interpretar `st_mode` sintético do NTFS como ACL.

## Frontend React/Vite

```bash
cd apps/web
npm ci
npm run build
```

O mantenedor executou `npm ci` e `npm run build` novamente após a remoção do bloco CSS órfão; TypeScript e Vite concluíram sem aviso CSS. O `package-lock.json` está presente. O npm reportou zero vulnerabilidades, com um aviso não fatal da política `allow-scripts` referente ao postinstall do esbuild.

O npm também avisou que o script de instalação de `esbuild` ainda não foi aprovado pelo mecanismo `allowScripts`. O build passou mesmo assim. Revise/aprove o script somente conforme a política de scripts do seu ambiente; não use aprovação automática indiscriminada.

## Docker Compose

O Compose mantém os oito serviços e quatro Dockerfiles. O mantenedor validou a interpolação e construiu as imagens usando `.env.example` como arquivo de placeholders, sem iniciar os serviços.

Para validar a interpolação e os builds sem criar um `.env` e sem usar credenciais reais, execute na raiz:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

`.env.example` contém somente placeholders e serve para `config`/`build`; **não execute `docker compose up` usando esses placeholders**. Para executar localmente, copie `.env.example` para `.env`, substitua os valores obrigatórios por segredos fortes e exclusivos e mantenha `.env` fora do Git.

O mantenedor executou os comandos a partir da raiz: `config --quiet` passou e os seis alvos `app`, `api`, `migrate`, `worker`, `backup` e `web` foram construídos. A primeira tentativa feita de dentro de `apps/web` falhou apenas porque `.env.example` é um caminho relativo ao diretório atual. Não execute `up` usando os placeholders.

## Segurança e Git

- O mantenedor executou Gitleaks com `--log-opts="--all" --redact --exit-code 1`: **nenhum vazamento encontrado**, nove commits examinados e aproximadamente 3,67 MB analisados.
- `.env.example` deve conter apenas placeholders; nunca versione `.env`, tokens, senhas, chaves privadas, dumps ou dados operacionais.
- `git -c core.whitespace=cr-at-eol diff --check` passou na cópia revisada; os hard breaks Markdown do Documento Geral foram convertidos para barra invertida. Avisos CRLF do Git no Windows são avisos de conversão de linha, não erros de whitespace.
- A branch de trabalho é `chore/phase-0-restructure`. O ZIP recebido mantém as alterações como working tree não commitado; não houve push, reset ou descarte de arquivos.
