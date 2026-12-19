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
| `mailpit` | Captura SMTP local opcional (`dev-mail`) | `axllent/mailpit:v1.35.1` |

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

`clamav` não publica sua porta no host; `clamav_private` é uma rede interna. A API não publica sua porta: somente o Nginx (`web`) compartilha a rede interna `api_edge`, com IP fixo `172.31.0.2`. O Nginx substitui `X-Forwarded-For` por `$remote_addr` (não usa `$proxy_add_x_forwarded_for`) e Uvicorn confia nesse header somente do IP `172.31.0.2`; assim, cabeçalhos falsificados enviados pelo cliente não entram no cálculo de rate limit. Não conecte outros serviços à rede `api_edge` sem revisar a configuração de proxy confiável.

O processo `api` recebe `IDENTITY_RATE_LIMIT_SECRET` e `PUBLIC_WEB_URL`; o processo `worker` usa `VULPES_PROCESS_ROLE=worker` e não recebe a chave HMAC de rate limiting, pois não executa endpoints de identidade. O container `api` define `VULPES_PROCESS_ROLE=api` e exige a chave independente em produção. O migrator é marcado `migrate` e não necessita dessa chave.

A imagem da API desativa o access log padrão do Uvicorn, pois ele inclui a query string. O Nginx utiliza um formato que registra `$uri`, não `$request`/`$args`, para que `code` e `state` do callback OIDC não apareçam nos logs. Não habilite logs com query strings em proxies/observabilidade externos.

Senhas e tokens são fornecidos por ambiente/`.env`, não por imagens ou documentação. Não usar `.env.example` como credencial operacional.

Para validar configuração e builds a partir da raiz:

```powershell
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build
```

Para iniciar, copie `.env.example` para `.env`, substitua todos os valores operacionais e crie `apps/analytics-legacy/config.json` a partir do template. Não publicar esses arquivos reais.

## Mailpit para desenvolvimento (M1.5)

Mailpit é opcional e só é iniciado com o profile `dev-mail`. A imagem é fixada em `axllent/mailpit:v1.35.1`; SMTP escuta na porta `1025` e a UI web na `8025`. Ambas as portas são publicadas somente em `127.0.0.1`. Não há relay configurado; mensagens são capturadas localmente e não encaminhadas a destinatários externos. A tag estável e as portas padrão são documentadas pelo projeto Mailpit e release correspondente.

Para iniciar apenas o capturador local:

```powershell
docker compose --profile dev-mail up -d mailpit
```

Abra `http://127.0.0.1:8025` para inspecionar mensagens. Para API executada no host Windows, configure no ambiente da API: `SMTP_ENABLED=true`, `SMTP_HOST=127.0.0.1`, `SMTP_PORT=1025`, `SMTP_FROM=noreply@vulpeswork.local`, `SMTP_SECURITY=none`. Para API/worker dentro do Compose, use `SMTP_HOST=mailpit`. Como o Compose padrão mantém `VULPES_ENV=production`, uma instalação local que captura e-mail pelo Mailpit deve alterar no `.env` `VULPES_ENV=development`, `PUBLIC_WEB_URL=http://localhost:8080`, `SMTP_ENABLED=true` e `SMTP_SECURITY=none` (e manter os segredos locais). Depois de habilitar SMTP no `.env`, recrie os serviços API/worker com o profile:

```powershell
docker compose --profile dev-mail up -d mailpit
docker compose --profile dev-mail up -d --force-recreate api worker
```

No profile padrão, SMTP continua desabilitado e Mailpit não é iniciado. Para executar a API diretamente no host com Vite, use `PUBLIC_WEB_URL=http://localhost:5173` e `SMTP_HOST=127.0.0.1`. `SMTP_SECURITY=none` é exclusivo de desenvolvimento/teste; produção com SMTP habilitado exige `starttls` ou `ssl`. Não use endereço Mailpit como servidor de produção.

## Dados locais e volumes

Os nomes de volumes observados no Compose são `vulpes_work_db`, `vulpes_work_uploads`, `clamav_db` e `vulpes_work_backups`. O texto de execução autorizou descartar esses volumes de desenvolvimento apenas se fossem identificados como pertencentes ao Vulpeswork. O ZIP recebido não continha volumes Docker, e o daemon Docker não foi usado nesta execução; portanto, nenhum volume foi removido nem declarado como encontrado. Não executar `docker system prune` para esta finalidade.

## Dependências por imagem

- **Analytics:** `infrastructure/docker/analytics.Dockerfile` usa `apps/analytics-legacy/pyproject.toml` e `uv.lock` com `uv sync --frozen`.
- **API/worker/migrate:** `infrastructure/docker/api.Dockerfile` usa `apps/api/pyproject.toml` e `uv.lock`, instalando dependências runtime com `uv sync --frozen --no-dev`.
- **Web:** `infrastructure/docker/web.Dockerfile` copia `package.json` e `package-lock.json` e instala com `npm ci`.
- **Backup:** `infrastructure/docker/backup.Dockerfile` mantém a imagem PostgreSQL e o script operacional próprios.

Analytics e API mantêm projetos `uv` separados; Web mantém npm. Não reintroduzir requirements redundantes sem consumidor comprovado.

## Limitações e evidência

Resultados históricos de testes/builds pertencem às execuções em que foram obtidos e não devem ser confundidos com validação desta rodada. A validação de `docker compose config` não é prova de operação ponta a ponta dos serviços. O serviço Mailpit é opcional e só existe quando o profile `dev-mail` está ativo. Esta página descreve a configuração operacional, não um relatório de execução.
