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

Os quatro Dockerfiles permanecem separados. O contexto de build continua na raiz para que os manifests/fontes em `apps/` e `infrastructure/` possam ser copiados. O `.dockerignore` exclui ambientes uv, `node_modules`, `dist`, caches Python, artefatos TypeScript e relatórios locais da Fase 0 para evitar enviar dependências da máquina hospedeira ao daemon.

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

Não execute `up` com `.env.example`: os placeholders não são credenciais operacionais. Para iniciar serviços, crie `.env` local a partir do exemplo e troque todos os valores obrigatórios por segredos fortes e exclusivos.

## Dependências por imagem

- **Analytics:** `infrastructure/docker/analytics.Dockerfile` usa `apps/analytics-legacy/pyproject.toml` e `uv.lock` com `uv sync --frozen`.
- **API/worker/migrate:** `infrastructure/docker/api.Dockerfile` usa `apps/api/pyproject.toml` e `uv.lock`, instalando dependências runtime com `uv sync --frozen --no-dev`.
- **Web:** `infrastructure/docker/web.Dockerfile` copia `package.json` e `package-lock.json` e instala com `npm ci`.
- **Backup:** `infrastructure/docker/backup.Dockerfile` mantém a imagem PostgreSQL e o script operacional próprios.

Os dois projetos Python continuam independentes; as restrições diferentes de Pillow não foram unificadas. Os manifests requirements antigos foram preservados temporariamente até a validação dos builds e do CI com esses novos caminhos. Não são mais referenciados pelos Dockerfiles/CI atualizados.

## Validação conhecida

No ambiente Windows do mantenedor:

- Analytics: 440/440 testes passaram; 1.605 avisos de depreciação NumPy/Pandas foram reportados sem falhas.
- API: 32/32 testes passaram após tornar a asserção de bits POSIX específica da plataforma.
- Alembic `heads` e `history`: passaram; `0002_evidence_retention` é o head.
- Frontend: `npm ci` e `npm run build` passaram sem aviso CSS; npm audit reportou zero vulnerabilidades.
- Compose: `docker compose --env-file .env.example config --quiet` passou a partir da raiz. Os seis alvos `app`, `api`, `migrate`, `worker`, `backup` e `web` foram construídos.
- `mypy domain application contracts`: nenhum issue em 20 arquivos. `pip-audit`: nenhuma vulnerabilidade conhecida.
- Gitleaks examinou nove commits e aproximadamente 3,67 MB em execução anterior, sem vazamentos.
- O Ruff reportou inicialmente 13 erros de ordenação de imports (`I001`); as mudanças correspondentes foram aplicadas, mas o comando ainda precisa ser repetido para confirmar zero erros.

A primeira chamada Docker feita dentro de `apps/web` falhou porque `.env.example` é relativo ao diretório atual; a repetição na raiz passou. Não executar `up` com `.env.example`: os placeholders servem apenas para interpolação/build. A spike RLS ainda depende de PostgreSQL descartável e deve ser executada pelo ambiente API antes de remover seu manifest transitório. Não execute migrations contra banco compartilhado/real durante a Fase 0.
