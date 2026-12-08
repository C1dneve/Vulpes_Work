# Docker Compose, banco e operação

## Serviços preservados

| Serviço | Responsabilidade | Dockerfile/Imagem |
|---|---|---|
| `app` | Development Analytics Streamlit | `infrastructure/docker/analytics.Dockerfile` |
| `db` | PostgreSQL 16 | `postgres:16-alpine` |
| `migrate` | Runner Alembic | `infrastructure/docker/api.Dockerfile` |
| `clamav` | Verificação de arquivos | `clamav/clamav:stable` |
| `api` | FastAPI | `infrastructure/docker/api.Dockerfile` |
| `worker` | Processamento assíncrono | `infrastructure/docker/api.Dockerfile` |
| `backup` | Backup do PostgreSQL e uploads | `infrastructure/docker/backup.Dockerfile` |
| `web` | Build React e Nginx | `infrastructure/docker/web.Dockerfile` |

Os quatro Dockerfiles permanecem separados. O contexto de build continua na raiz para que manifests/fontes em `apps/` e `infrastructure/` possam ser copiados. `.dockerignore` exclui ambientes uv, `node_modules`, `dist`, caches Python, artefatos TypeScript e relatórios locais da Fase 0.

## Caminhos, volumes e capacidades

- `infrastructure/database/init/` é montado no entrypoint do PostgreSQL.
- `apps/analytics-legacy/config.json` é montado no container Analytics.
- `apps/api/migrations/` é copiado para o container da API.
- `infrastructure/backup/backup.sh` é usado pelo Dockerfile de backup.
- Volumes persistentes do banco, uploads, assinaturas ClamAV e backups permanecem declarados.
- Healthchecks, dependências entre serviços, portas e redes são preservados no Compose.

## Integrações simuladas

`VULPES_FAKE_INTEGRATIONS` é explicitamente `false` no Compose da API e do worker. No código, o valor padrão também é `false`; fakes Jira/GitHub somente são selecionados com configuração explícita em desenvolvimento/teste. Produção rejeita a tentativa de ativá-los. Nenhum adaptador real foi inventado: sem configuração real, a integração é apresentada como indisponível/não configurada.

## Segurança

`clamav` não publica sua porta no host; `clamav_private` é uma rede interna. Senhas e tokens são fornecidos por ambiente/`.env`, não por imagens ou documentação. Backup, ClamAV e volumes foram preservados.

Para validar Compose no Windows PowerShell sem criar `.env`, use o arquivo de placeholders somente para interpolação e build:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Não execute `up` com `.env.example`: placeholders não são credenciais operacionais. Para iniciar serviços, crie `.env` local a partir do exemplo e troque todos os valores obrigatórios por segredos fortes e exclusivos.

## Dependências por imagem

- **Analytics:** `infrastructure/docker/analytics.Dockerfile` usa `apps/analytics-legacy/pyproject.toml` e `uv.lock` com `uv sync --frozen`.
- **API/worker/migrate:** `infrastructure/docker/api.Dockerfile` usa `apps/api/pyproject.toml` e `uv.lock`, instalando dependências runtime com `uv sync --frozen --no-dev`.
- **Web:** `infrastructure/docker/web.Dockerfile` copia `package.json` e `package-lock.json` e instala com `npm ci`.
- **Backup:** `infrastructure/docker/backup.Dockerfile` mantém a imagem PostgreSQL e o script operacional próprios.

Os dois projetos Python continuam independentes; as restrições diferentes de Pillow não foram unificadas. Os quatro manifests requirements antigos da raiz foram removidos após a confirmação de que não existiam consumidores fora deles e de que uv, Docker, Compose e CI usavam os manifests atuais. O projeto RLS isolado também reutiliza o ambiente uv da API e não mantém requirements próprio.

## Validação confirmada

No ambiente do mantenedor:

- Analytics: 440/440 testes passaram; 1.605 avisos de depreciação NumPy/Pandas foram reportados sem falhas.
- API: 32/32 testes passaram.
- Ruff: `All checks passed!`; mypy: zero issues em 20 arquivos; pip-audit: nenhuma vulnerabilidade conhecida.
- Frontend: `npm ci` e `npm run build` passaram sem aviso CSS; npm audit reportou zero vulnerabilidades.
- Compose: `docker compose --env-file .env.example config --quiet` passou a partir da raiz.
- Docker: seis alvos `app`, `api`, `migrate`, `worker`, `backup` e `web` foram construídos com sucesso; cobrem os quatro Dockerfiles. `db` e `clamav` usam imagens upstream.
- Alembic: `0002_evidence_retention` é o head e o histórico contém as duas revisions.
- Spike RLS: 6/6 testes passaram em PostgreSQL descartável usando o ambiente API; o Compose espera pelo healthcheck e as fixtures têm retry limitado.
- Gitleaks 8.30.1: varredura local do histórico disponível terminou com `no leaks found`; o mantenedor também confirmou o CI remoto verde, incluindo o job Gitleaks.

O build de seis imagens é uma validação de build, não um teste de operação ponta a ponta dos oito serviços simultaneamente. Não executar migrations em banco real/compartilhado durante esta fase.

## Nota de proveniência da validação — 08/12/2026

Os resultados listados acima são evidências históricas dos snapshots/ambientes descritos no próprio documento; não foram reexecutados nesta preparação documental. O mantenedor confirmou posteriormente que a estabilização foi validada e que o GitHub Actions passou. Essa confirmação não foi associada a um SHA específico nesta documentação, pois a consulta independente ao GitHub remoto falhou por indisponibilidade de DNS no ambiente atual. Esta tarefa não executou build, `docker compose`, migrations nem testes de aplicação.
