# ADR-002 — Sessão server-side, cookie e proteção CSRF

- **Estado:** Implementado em M1.3. O login local emite `vw_session`; as dependências `CurrentSessionDep` e `ContextDep` resolvem e renovam a sessão no servidor, com CSRF sincronizador e auditoria de eventos. A integração frontend foi implementada em M1.5; a validação integrada M1.2–M1.5 será feita pelo mantenedor no checkpoint M1.6.
- **Data:** 17/12/2026
- **Escopo:** autenticação de navegador e contexto de sessão da API. Não altera a regra de identidade global nem antecipa M2.

## 1. Contexto

O navegador atualmente recebe um token Bearer e o React o mantém em `sessionStorage`. Esse mecanismo expõe a credencial ao JavaScript e não atende ao contrato de sessão aprovado para M1. A aplicação já mantém `UserSession` no banco e usa `SessionMiddleware` para estado temporário de OIDC; são finalidades distintas.

## 2. Decisão

A sessão da aplicação é opaca, persistida e validada no servidor. O endpoint de login emite `vw_session`; `CurrentSessionDep` e `ContextDep` resolvem a sessão no servidor e não usam Bearer para o navegador:

- Gerar token aleatório com pelo menos 256 bits de entropia usando biblioteca criptográfica padrão.
- Persistir somente SHA-256 do token em `UserSession`; nunca devolver o token no JSON, URL, logs ou telemetria.
- Emitir cookie `vw_session` com `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` em produção e sem `Domain` por padrão.
- A expiração por inatividade será de **12 horas**; a expiração absoluta será de **7 dias**. A próxima expiração será `min(agora + 12h, absolute_expires_at)`.
- Persistir `last_activity_at`, `expires_at`, `absolute_expires_at` e `revoked_at`. Atualizar a expiração por atividade de forma controlada, sem escrever em todas as leituras quando não houver necessidade.
- Logout revoga a sessão atual; logout-all revoga todas as sessões ativas do usuário. Reset de senha, desativação/bloqueio e eventos definidos pela política de segurança revogam as sessões afetadas.
- Uma sessão revogada ou expirada nunca é reativada por uma requisição com o token antigo.
- A autenticação do navegador usa `credentials: "include"`; não há fallback Bearer para o React nem tokens de sessão em `localStorage`/`sessionStorage`.

### CSRF

Adotar token sincronizador vinculado à sessão persistida:

1. Criar token CSRF aleatório por sessão, separado do token de autenticação; persistir somente seu hash na sessão.
2. Expor o valor ao frontend por um endpoint autenticado de leitura (`GET /auth/csrf`) ou contrato equivalente sem colocá-lo em cookie acessível ao JavaScript.
3. Exigir `X-CSRF-Token` em `POST`, `PUT`, `PATCH` e `DELETE` autenticados por cookie.
4. Validar o token em relação à sessão atual com comparação em tempo constante.
5. Validar `Origin` e, quando necessário, `Referer` contra allowlist explícita de origens confiáveis. `SameSite=Lax` é defesa complementar, não substitui essas verificações.
6. Rejeitar requisições mutáveis sem token, com token incorreto ou origem não permitida.
7. O callback OIDC não usa o token CSRF genérico: depende do contrato OIDC de `state`, `nonce` e PKCE, com proteção contra replay.

As respostas de páginas/fluxos sensíveis devem usar `Cache-Control: no-store` e `Referrer-Policy: no-referrer` quando aplicável. O frontend remove tokens temporários da barra de endereço após consumi-los.

## 3. Compatibilidade e transição

- `Authorization: Bearer` deixa de ser o mecanismo de autenticação do navegador.
- Rotas internas não-web que precisem de outro principal deverão ter finalidade e escopo documentados; não podem reexpor Bearer como padrão do frontend.
- `X-Organization-ID` continua sendo apenas contexto legado de tenant. Ele nunca autentica nem concede membership.
- O cookie temporário do `SessionMiddleware` usado pelo OIDC terá nome, finalidade, escopo e expiração separados do cookie `vw_session`.

## 4. Evidências exigidas na implementação

Testar atributos do cookie; sessão idle e absoluta; renovação limitada; revogação individual e global imediata; conta desativada; CSRF ausente/incorreto/válido; Origin não permitido; same-origin legítimo; cookie injection; ausência de token em URL, storage e logs; regressão das rotas Organization legadas.

## 5. Consequências

A API passa a ser a única autoridade sobre sessão. O frontend precisa recuperar o estado por consulta à API e buscar o token CSRF separadamente. A tabela `vw_user_sessions` contém expiração absoluta, atividade recente e hash CSRF. O M1.3 também adiciona auditoria global para criação/revogação de sessões e eventos de identidade. O worker não possui privilégio de leitura ou escrita na tabela de sessões ou na trilha de auditoria.
