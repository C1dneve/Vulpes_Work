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

Os quatro Dockerfiles permanecem separados. O contexto de build continua na raiz para que manifests/fontes em `apps/` e `infrastructure/` possam ser copiados. `.dockerignore` exclui ambientes uv, `node_modules`, `dist`, caches, segredos, `AGENTS.md`, configuração real do Analytics e documentação histórica não necessária aos builds.

## Configuração local do Analytics

- `apps/analytics-legacy/config.example.json` é o template público/versionado, sem nomes reais de organizações, repositórios ou usuários.
- `apps/analytics-legacy/config.json` é a configuração efetiva local e ignorada pelo Git.
- Criar com `Copy-Item apps/analytics-legacy/config.example.json apps/analytics-legacy/config.json` no PowerShell, ou `cp apps/analytics-legacy/config.example.json apps/analytics-legacy/config.json` em shell POSIX.
- O volume do serviço `app` monta o arquivo no caminho `/app/config.json` em modo somente leitura e com `create_host_path: false`. Se o arquivo não existir, Compose não cria silenciosamente um diretório no host; o operador deve criar a configuração explicitamente.
- `.env` é carregado por `env_file` do Compose; não há bind mount redundante de `.env` no container Analytics.

## Caminhos, volumes e capacidades

- `infrastructure/database/init/` é montado no entrypoint do PostgreSQL.
- `apps/api/migrations/` é copiado para o container da API.
- `infrastructure/backup/backup.sh` é usado pelo Dockerfile de backup.
- Volumes persistentes do banco, uploads, assinaturas ClamAV e backups permanecem declarados.
- Healthchecks, dependências entre serviços, portas e redes permanecem configurados.
- Os serviços não foram removidos apenas para reduzir o Compose.

## Integrações simuladas

`VULPES_FAKE_INTEGRATIONS` é explicitamente `false` no Compose da API e do worker. No código, o valor padrão também é `false`; fakes Jira/GitHub somente são selecionados com configuração explícita em desenvolvimento/teste. Produção rejeita a tentativa de ativá-los. Sem adaptador real configurado, a integração deve aparecer como indisponível/não configurada, sem simular sucesso.

## Segurança e operação

`clamav` não publica sua porta no host; `clamav_private` é uma rede interna. Senhas e tokens são fornecidos por ambiente/`.env`, não por imagens ou documentação. Não usar `.env.example` como credencial operacional.

Para validar configuração e builds a partir da raiz:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Para iniciar, copie `.env.example` para `.env`, substitua todos os valores operacionais e crie `apps/analytics-legacy/config.json` a partir do template. Não publicar esses arquivos reais.

## Dados locais e volumes

Os nomes de volumes observados no Compose são `vulpes_work_db`, `vulpes_work_uploads`, `clamav_db` e `vulpes_work_backups`. O texto de execução autorizou descartar esses volumes de desenvolvimento apenas se fossem identificados como pertencentes ao Vulpeswork. O ZIP recebido não continha volumes Docker, e o daemon Docker não foi usado nesta execução; portanto, nenhum volume foi removido nem declarado como encontrado. Não executar `docker system prune` para esta finalidade.

## Dependências por imagem

- **Analytics:** `infrastructure/docker/analytics.Dockerfile` usa `apps/analytics-legacy/pyproject.toml` e `uv.lock` com `uv sync --frozen`.
- **API/worker/migrate:** `infrastructure/docker/api.Dockerfile` usa `apps/api/pyproject.toml` e `uv.lock`, instalando dependências runtime com `uv sync --frozen --no-dev`.
- **Web:** `infrastructure/docker/web.Dockerfile` copia `package.json` e `package-lock.json` e instala com `npm ci`.
- **Backup:** `infrastructure/docker/backup.Dockerfile` mantém a imagem PostgreSQL e o script operacional próprios.

Analytics e API mantêm projetos `uv` separados; Web mantém npm. Não reintroduzir requirements redundantes sem consumidor comprovado.

## Limitações e evidência

Resultados históricos de testes/builds são descritos nos documentos de execução da preparação anterior e não devem ser confundidos com validação desta rodada. Consulte [`../EXECUCAO_PRE_FASE_1_V1.2.md`](../EXECUCAO_PRE_FASE_1_V1.2.md) para os comandos reexecutados, resultados e limites. A validação de `docker compose config` não é prova de operação ponta a ponta dos oito serviços.
