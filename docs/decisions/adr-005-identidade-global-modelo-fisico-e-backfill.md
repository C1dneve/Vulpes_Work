# ADR-005 — Evolução física da identidade global e backfill M1.1

- **Estado:** Aceita como decisão técnica de implementação do M1.1
- **Data:** 17/12/2026
- **Escopo:** M1.1 — modelo de identidade e migration `0003_global_identity_models`
- **Decisões de produto relacionadas:** AUTH-01 e AUTH-02, aprovadas em 17/12/2026

## Contexto

A baseline `0001` já possui a tabela global `vw_users`, referenciada por memberships, papéis, auditoria, convites e demais módulos Organization legados. Criar uma segunda tabela de usuários ou substituir os identificadores quebraria essas relações. A tabela também armazena `oidc_issuer` e `oidc_subject`, usados pelo fluxo Google anterior.

A revisão `0001` foi congelada e `0002` já é uma migration histórica. A evolução deve ocorrer em uma nova revision sequencial, sem reescrever as antigas.

## Decisão

1. **Manter `vw_users` como tabela física única de contas.** O conceito `UserAccount` é representado pela evolução do modelo `User` existente; os IDs e FKs não mudam.
2. **Preservar os nomes legados de campos.** `email` continua compatível com os módulos antigos; `full_name` representa o nome de exibição (`display_name` no modelo); `is_active` continua sendo a fonte persistida do estado (`status` é uma projeção `active`/`disabled`).
3. **Normalização no banco.** `email_normalized` é uma coluna gerada por `lower(trim(email))` e possui índice único. A coluna legada `email` é normalizada no backfill para manter os leitores antigos compatíveis. A camada ORM também normaliza novos valores de `email`.
4. **Credencial e verificação são extensões nullable.** `password_hash` e `email_verified_at` são adicionados sem inventar credenciais ou prova de verificação para contas legadas.
5. **Identidades externas são normalizadas em `vw_external_identities`.** Unicidade `(provider, issuer, subject)`; `provider='google'` no M1. As colunas legadas `oidc_issuer` e `oidc_subject` permanecem durante M1 para compatibilidade.
6. **Backfill OIDC fail-closed.** Pares completos com issuer Google aceito são copiados. Pares incompletos, issuers não reconhecidos, e-mails vazios ou colisões após `lower(trim(email))` interrompem a migration antes da alteração do schema. Nenhuma conta é mesclada ou escolhida automaticamente.
7. **Verificação e recuperação são separadas.** `vw_email_verifications` e `vw_password_resets` guardam somente `token_hash`, validade, consumo e revogação. Cada usuário pode ter no máximo um token ativo de cada finalidade, por índice único parcial.
8. **Sessões preservam o estado anterior.** `absolute_expires_at` recebe o antigo `expires_at`, e `last_activity_at` recebe `created_at`, pois a baseline não registrava atividade confiável. Isso não prolonga sessões antigas. O novo modelo aplica defaults para novas sessões, mas a lógica completa de renovação permanece em M1.3.
9. **Tabelas globais novas são exclusivas do runtime da API.** No PostgreSQL, recebem `ENABLE` e `FORCE ROW LEVEL SECURITY` com policy para `vulpes_runtime`; `vulpes_worker` não recebe grants nem policy nessas tabelas.
10. **Downgrade é condicionado à preservação dos dados.** A reversão só ocorre se tokens ainda não tiverem sido gravados, credenciais locais não existirem, todas as identidades externas puderem ser reconstruídas das colunas legadas, a verificação de e-mail mantiver a proveniência do backfill e os campos novos de sessão ainda refletirem os valores históricos. Caso contrário, o downgrade é bloqueado com erro explícito.

## Alternativas consideradas

- **Nova tabela `user_accounts`: rejeitada.** Duplicaria o catálogo de usuários e exigiria migração de todas as FKs existentes, fora do escopo M1.1 e com risco desnecessário.
- **Remover as colunas OIDC antigas imediatamente: rejeitada.** Quebraria compatibilidade com o serviço/router antigo antes da entrega do novo fluxo em M1.4.
- **Resolver colisões de e-mail automaticamente: rejeitada.** Não há evidência para decidir se duas contas legadas representam a mesma pessoa.
- **Dar acesso global ao worker: rejeitada.** Processamento em background não precisa consultar credenciais, identidades externas ou tokens de verificação/reset nesta etapa.

## Consequências e riscos

- O esquema físico permanece compatível com as FKs e IDs atuais.
- O novo campo gerado e o índice único impedem divergência entre `email` e a chave de comparação canônica.
- Ambientes com duplicidades normalizadas ou dados OIDC incompletos precisam de saneamento manual documentado antes do upgrade; a migration não tenta corrigir identidade por inferência.
- `email_verified_at` só é preenchido no backfill para contas com vínculo Google legado completo, pois o fluxo anterior exigia `email_verified=true`. Contas locais sem evidência permanecem não verificadas.
- A migration foi exercitada em SQLite para fresh/upgrade/backfill/downgrade seguro. O teste PostgreSQL da revision verifica grants, RLS e o upgrade de uma base populada em `0002`; a execução dessa bateria em PostgreSQL real deve ser confirmada no ambiente do mantenedor.

## Evidências

- Migration: `apps/api/migrations/versions/0003_global_identity_models.py`.
- Modelos: `apps/api/vulpes_work/modules/identity/models.py`.
- Testes: `tests/api/test_identity_migration.py` e `tests/api/test_postgres_migration_baseline.py`.
