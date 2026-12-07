# Desenvolvimento local

> Este documento descreve os comandos canônicos. Os resultados da última estabilização pré-Fase 1 estão registrados em um relatório local, não versionado, em `docs/fase-0/21-estabilizacao-pre-fase-1.md`; resultados de checkpoints anteriores não comprovam automaticamente a cópia mais recente.

## Analytics legado (Streamlit)

```powershell
cd apps/analytics-legacy
uv lock --check
uv sync --frozen --all-groups
uv run --frozen streamlit run app.py
uv run --frozen pytest ../../tests/analytics -q
uv run --frozen ruff check . ../../tests/analytics
uv run --frozen mypy domain application contracts
uv run --frozen pip-audit
```

O Analytics é um projeto uv independente, com `pyproject.toml` e `uv.lock` próprios. Na baseline anterior, o mantenedor confirmou **440 testes aprovados**, sem exclusões; também foram reportados 1.605 avisos de depreciação NumPy/Pandas, sem falhas. Na última execução pré-Fase 1, a instalação/sincronização ficou bloqueada por rede e a suíte não foi coletada por falta de Streamlit no ambiente. Portanto, repita os comandos acima no ambiente completo antes de considerar a cópia mais recente validada. Os resultados anteriores de Ruff, mypy e pip-audit também pertencem à baseline anterior.

## API e worker

```powershell
cd apps/api
uv lock --check
uv sync --frozen --all-groups
uv run --frozen pytest ../../tests/api -q
uv run --frozen alembic -c alembic.ini heads
uv run --frozen alembic -c alembic.ini history
```

A API é um projeto uv independente. Na baseline anterior, o mantenedor confirmou **32/32 testes aprovados**. Na última rodada pré-Fase 1, **36 testes passaram** usando o Python/pytest global, mas `uv sync --frozen` ficou bloqueado por rede; essa execução não comprova o resultado no ambiente uv travado. Alembic reconheceu `0002_evidence_retention` como head. A verificação estrita dos bits POSIX `0600`/`0700` é aplicada em POSIX/Linux; no Windows, o teste valida criação e isolamento do caminho sem interpretar `st_mode` sintético do NTFS como ACL.

## Frontend React/Vite

```powershell
cd apps/web
npm ci
npm run build
```

`package-lock.json` está versionado. Na baseline anterior, `npm ci` e `npm run build` foram confirmados. Na última rodada pré-Fase 1, `npm ci` ficou bloqueado por indisponibilidade de rede e o build não foi aprovado após as alterações de interface; repita ambos os comandos nesta cópia antes de considerar o frontend validado. O relatório local, não versionado, da Pré-Fase 1 contém o estado detalhado.

## Docker Compose

Valide interpolação, caminhos e builds a partir da raiz do repositório:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

O mantenedor confirmou `config --quiet` e os seis alvos de imagem (`app`, `api`, `migrate`, `worker`, `backup`, `web`). `.env.example` contém somente placeholders e serve para validação/build; não execute `docker compose up` com esses valores. Para executar serviços, crie `.env` local e substitua todos os valores obrigatórios por segredos fortes e exclusivos. Mantenha `.env` fora do Git.

## Spike RLS isolada

A prova usa PostgreSQL descartável e dependências do projeto API; não possui manifest Python separado.

```powershell
# Na raiz do repositório
docker compose -f spikes/rls/compose.yaml up -d --wait --wait-timeout 90

$env:RLS_ADMIN_DATABASE_URL = 'postgresql+psycopg://rls_admin:spike_admin_password@localhost:55432/rls_demo'
$env:RLS_APP_DATABASE_URL = 'postgresql+psycopg://rls_app:rls_spike_only_password@localhost:55432/rls_demo'

uv run --project apps/api --frozen pytest -c apps/api/pyproject.toml spikes/rls/tests -m spike -q

docker compose -f spikes/rls/compose.yaml down -v
```

Resultado confirmado pelo mantenedor: **6/6 testes aprovados**. O healthcheck aguarda `pg_isready`; as fixtures repetem `SELECT 1` por até 60 segundos. As credenciais são exclusivas do banco descartável e nunca devem ser reutilizadas. A spike não integra RLS ao runtime da aplicação nem aprova a política multi-tenant da Fase 1.

## Segurança e Gitleaks

Para examinar a working tree e o histórico Git completo disponível localmente:

```powershell
gitleaks detect --source . --log-opts="--all" --redact --no-color --exit-code 1
```

O mantenedor executou Gitleaks 8.30.1; foram examinados 8 commits e aproximadamente 4,69 MB, com resultado `no leaks found`. O CI remoto também foi confirmado verde. O `.gitleaksignore` contém somente exceções específicas por fingerprint/arquivo/regra/linha; não desativa regras globalmente nem ignora diretórios inteiros. Dez exceções históricas `sourcegraph-access-token` correspondem a hashes de objetos Git em linhas `index ...` de um patch antigo, não a tokens. Dois achados `generic-api-key` foram identificados como placeholder de exemplo e fixture de teste.

## Dependências e manifests

- Analytics: `apps/analytics-legacy/pyproject.toml` + `uv.lock`.
- API/worker: `apps/api/pyproject.toml` + `uv.lock`.
- Web: `apps/web/package.json` + `package-lock.json`.

Os quatro arquivos `requirements*.txt` da raiz foram removidos depois que a busca final confirmou ausência de consumidores e o mantenedor validou uv, Docker e CI. `spikes/rls/requirements-spike.txt` também foi removido porque suas dependências já são fornecidas pelo grupo dev da API.

## Git e checkpoint

A branch de reestruturação é `chore/phase-0-restructure`. O checkpoint de código recebido (`1c0f943`) estava sincronizado com `origin/chore/phase-0-restructure`. A limpeza de documentação e remoção dos quatro manifests requirements foi registrada em um checkpoint local subsequente; a branch ficou um commit à frente de `origin`. Não houve push. O CI verde informado pelo mantenedor corresponde ao checkpoint de código anterior; publicar o checkpoint de limpeza dispara a validação remota sobre o HEAD atualizado. Após validar byte a byte que 60 alertas de status eram apenas metadados de stat/finais de linha, o índice Git foi atualizado sem mudar blobs; a working tree está limpa.
