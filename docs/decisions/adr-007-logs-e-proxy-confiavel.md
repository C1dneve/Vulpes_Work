# ADR-007 — Logs sem query string e proxy confiável para a API

- **Estado:** Implementado na preparação M1.3/M1.4; validação operacional do Compose permanece no checkpoint integrado.
- **Data:** 18/12/2026
- **Escopo:** evitar exposição de Authorization Code/state OIDC em logs e preservar IP real para rate limiting sem confiar em headers enviados diretamente pelo cliente.

## Contexto

O callback OAuth/OIDC recebe `code` e `state` na query string. Logs de acesso padrão do Uvicorn e formatos Nginx baseados em `$request` podem registrar esses valores. Ao mesmo tempo, o rate limiting por IP precisa enxergar o endereço real do cliente quando a API opera atrás do Nginx no Compose.

## Decisão

- Desabilitar access log padrão do Uvicorn (`--no-access-log`). Logs de aplicação continuam registrando request ID, sem URL/query string.
- O Nginx usa formato de acesso baseado em método e `$uri`, não `$request`, `$args` ou `Referer`.
- Criar a rede interna Compose `api_edge`, compartilhada somente por `web` e `api`, com IP fixo Nginx `172.31.0.2`.
- O Nginx sobrescreve `X-Forwarded-For` com `$remote_addr` (não preserva um header XFF enviado pelo cliente). Uvicorn confia headers de proxy somente do IP `172.31.0.2` (`--forwarded-allow-ips=172.31.0.2`). Não adicionar outros serviços a essa rede sem revisar o limite de confiança.
- O serviço `api` recebe `IDENTITY_RATE_LIMIT_SECRET` e `PUBLIC_WEB_URL`. O worker usa `VULPES_PROCESS_ROLE=worker` e não recebe o segredo HMAC de rate limiting. A API em produção exige `VULPES_PROCESS_ROLE=api` e segredo independente de 32+ bytes.

## Consequências

- Códigos OAuth/OIDC não aparecem em access logs padrão da API/Nginx.
- A API recebe `request.client.host` derivado do proxy confiável para rate limits por IP.
- O subnet `172.31.0.0/29` precisa permanecer sem conflito no host; se for alterado, atualizar em conjunto os IPs Compose e a allowlist Uvicorn.
- Operadores não devem reativar log com query string em proxy, gateway ou telemetria externa.
