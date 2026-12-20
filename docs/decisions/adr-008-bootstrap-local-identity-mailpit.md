# ADR-008 — Bootstrap do Owner, e-mail transacional e Mailpit local

- **Estado:** Aceita para implementação M1.5
- **Data:** 18/12/2026
- **Escopo:** M1.5 — Frontend, Bootstrap e Mailpit

## Contexto

O M1 já dispõe de cadastro global, credenciais locais, verificação e recuperação por e-mail, sessão por cookie e Google OIDC. A primeira inicialização da instalação, porém, continua exigindo a criação excepcional de `Organization` + Owner. A experiência web precisa consumir esses contratos sem reintroduzir Bearer no navegador, e os fluxos de e-mail precisam ser exercitáveis localmente sem enviar mensagens reais.

## Decisões

1. O bootstrap inicial continua protegido por token operacional de uso único e transação atômica.
2. O Owner inicial é criado pelo mesmo serviço de identidade local usado pelo cadastro: normalização, política de senha, Argon2id e `EmailVerification` de uso único.
3. O Owner não recebe sessão normal antes da verificação do e-mail. Falha de SMTP não desfaz nem duplica o bootstrap já confirmado; o usuário pode solicitar reenvio após configurar o serviço.
4. A API continua usando o contrato `Mailer`; SMTP é um adaptador e Mailpit é apenas o destino de captura de desenvolvimento. Nenhum provedor de produção foi escolhido.
5. As mensagens de verificação e recuperação têm versão texto e HTML. Tokens continuam single-use, hash-only no banco, e não são registrados em logs.
6. Mailpit é um serviço Docker Compose opcional, associado somente ao profile `dev-mail`, com versão fixada `axllent/mailpit:v1.35.1`, SMTP na porta 1025 e UI na 8025. As portas publicadas ficam limitadas a `127.0.0.1`; não existe relay externo configurado.
7. `SMTP_SECURITY=none` é permitido apenas em desenvolvimento/teste. Se SMTP estiver habilitado em produção, é obrigatório `starttls` ou `ssl`.
8. O frontend usa somente cookie HttpOnly `vw_session`, `credentials: include`, header `X-CSRF-Token` em mutations autenticadas e contexto Organization via `X-Organization-ID`. Nenhum access token é persistido ou enviado por JavaScript.
9. Tokens de verificação e recuperação são lidos da URL uma única vez e removidos do histórico antes de montar React. O shell web define `Cache-Control: no-store` e `Referrer-Policy: no-referrer`; logs Nginx continuam registrando `$uri`, sem query string.
10. O dashboard e o legado Organization permanecem operacionais; M1.5 não implementa Project-first nem reconstrói o dashboard.

## Consequências

- O fluxo inicial termina em verificação de e-mail antes do primeiro login.
- Um ambiente sem SMTP consegue criar a instalação de forma consistente, mas precisa configurar Mailpit/SMTP e solicitar reenvio para concluir a verificação.
- A homologação do navegador deve validar autenticação, expiração/revogação, mensagens de e-mail e seleção Organization como bateria M1.6.
- O CI geral continua sendo checkpoint final da Fase 1, não gate para cada milestone.

## Riscos e controles

- **SMTP desligado ou indisponível:** resposta pública não enumera contas; `email_delivery_configured` reflete somente configuração geral; logs não incluem endereço, token nem conteúdo.
- **Exposição de token em URL:** remoção imediata da query no cliente, `Referrer-Policy`, `Cache-Control` e logs sem args.
- **CSRF em múltiplas abas:** cliente tenta renovar uma vez somente quando a API identifica erro `csrf_*`; erros 403 de autorização não são repetidos.
- **Ambiente de produção usando SMTP sem TLS:** configuração é rejeitada quando SMTP está habilitado com segurança `none`.

## Evidências esperadas no M1.6

- Build TypeScript/Vite e navegação real no navegador.
- Cadastro, verificação, reenvio, recuperação e redefinição via Mailpit.
- Bootstrap único do Owner com senha e verificação.
- Cookie HttpOnly/Secure em produção, CSRF, logout e expiração.
- Google login e linking com credenciais de homologação.
- PostgreSQL real, suíte completa e CI final.
