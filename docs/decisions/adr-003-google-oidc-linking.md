# ADR-003 — Google OIDC e associação explícita de identidades

- **Estado:** Implementado em M1.4 com Authlib e testes de contrato usando provedor simulado. A estrutura física e o backfill de identidade externa foram adicionados em M1.1.
- **Data:** 17/12/2026
- **Escopo:** autenticação Google e associação de identidade externa a uma conta global existente.

## 1. Contexto

O sistema atual já possui uma integração OIDC com Authlib e colunas legadas `oidc_issuer`/`oidc_subject` na tabela `vw_users`. O M1 introduz identidade externa explícita sem criar uma segunda tabela de usuários e sem permitir takeover por igualdade de e-mail.

## 2. Decisão

- Google será o único provedor externo do M1.
- Reutilizar Authlib, presente nas dependências travadas do projeto, para Authorization Code Flow e validação OIDC. Não implementar validação manual de JWT/assinatura quando Authlib oferecer o mecanismo apropriado.
- Exigir PKCE S256, `state`, `nonce`, validação de issuer, audience, assinatura, expiração, claims e subject estável. Validar `email_verified` antes de criar conta Google nova.
- O contexto OIDC temporário é separado da sessão autenticada `vw_session`; deve ter finalidade própria, expiração curta, uso único e cookies/armazenamento distintos. Não retornar access token na URL, fragmento ou query string.
- A identidade externa é identificada pelo conjunto `(provider, issuer, subject)` e deve possuir constraint única. Dados de perfil vindos do provedor não substituem os claims validados e não são fonte de autorização.

### Cenários

**Conta Google nova:** se a identidade externa ainda não existir e o e-mail vier verificado, criar a conta global, criar `ExternalIdentity` e iniciar sessão local. Não criar Organization automaticamente.

**Mesmo e-mail de uma conta local sem vínculo:** não associar automaticamente e não autenticar na conta local. Orientar o usuário a entrar pelo método já cadastrado e iniciar associação explícita a partir da conta autenticada.

**Associação explícita:** exigir sessão autenticada, reautenticação por senha para conta local, até 5 tentativas por usuário/IP em 15 minutos com contador persistente HMAC, fluxo OIDC próprio e validação completa de state/nonce/PKCE/issuer/audience/subject. Rejeitar a operação se o subject já pertencer a outra conta; gravar evento de auditoria; consumir o contexto temporário para impedir replay.

**Identity já vinculada:** autenticar somente a conta associada ao par validado de issuer/subject. Não procurar ou fundir conta por e-mail isoladamente.

## 3. Segurança e privacidade

- `state`, `nonce` e verifier PKCE são aleatórios, correlacionados à tentativa e invalidados após callback válido ou inválido.
- A URL de retorno é escolhida por allowlist/configuração; nenhum `redirect_uri` arbitrário do frontend é aceito.
- Falhas de callback não revelam existência de conta ou detalhes de identidade externa; o navegador é redirecionado para uma URL limpa sem manter código de autorização na barra de endereço. Logs de acesso não incluem query strings. A reautenticação para associação Google é limitada a 5 falhas por usuário/IP em 15 minutos.
- Tokens do Google não são usados como sessão do Vulpeswork e não são persistidos sem necessidade de integração autorizada.
- A associação/desassociação é auditada sem armazenar tokens, códigos de autorização ou claims sensíveis desnecessários.

## 4. Migração e compatibilidade

- Evoluir `vw_users`; não criar uma segunda tabela de usuários.
- Criar `ExternalIdentity` e constraint única `(provider, issuer, subject)` em nova revision após o freeze Alembic.
- Fazer backfill de `oidc_issuer`/`oidc_subject` legados com detecção prévia de duplicidades e inconsistências.
- Preservar IDs de usuário e FKs de Organization/memberships/roles/invitations. As colunas legadas permanecem durante M1.

## 5. Testes exigidos

Login válido; subject já vinculado; identidade nova; e-mail não verificado; mesmo e-mail de conta local; associação autenticada com reautenticação; subject associado a outra conta; state/nonce/PKCE/issuer/audience inválidos; replay; redirect não permitido; e nenhuma dependência de credenciais reais do Google nos testes.
