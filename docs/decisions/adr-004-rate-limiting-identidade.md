# ADR-004 — Rate limiting persistente para identidade

- **Estado:** Implementado em M1.2 na revisão `0004_identity_rate_limits`; testes SQLite aprovados localmente e integração PostgreSQL concorrente adicionada à bateria do mantenedor.
- **Data:** 17/12/2026
- **Escopo:** limites de cadastro, login, recuperação e reenvio de verificação. Não adiciona serviço de infraestrutura externo.

## 1. Contexto

Os limites aprovados precisam funcionar com vários processos da API. Contadores exclusivamente em memória local permitem contornar limites ao alternar workers/processos e não são adequados para um sistema de autenticação global.

## 2. Decisão

Usar contadores persistentes no PostgreSQL, com operações atômicas (`INSERT ... ON CONFLICT ... DO UPDATE ... RETURNING`) e transação curta. Não introduzir Redis ou serviço adicional nesta etapa.

A estrutura `vw_identity_rate_limits` registra escopo, digest HMAC, início da janela, contador, expiração e atualização. A chave de conta/IP é derivada com HMAC de `IDENTITY_RATE_LIMIT_SECRET`; e-mail e IP em texto puro não são armazenados na tabela de contadores. O segredo é obrigatório no processo `api` em produção, deve ter pelo menos 32 bytes e ser diferente de `VULPES_SECRET_KEY`. O processo `worker` não recebe esse segredo e não instancia o limitador; a aplicação falha fechada (`503`) se o limitador for usado sem chave configurada. A operação usa `INSERT ... ON CONFLICT DO UPDATE ... RETURNING`, commit independente do fluxo de negócio e limpeza indexada de linhas expiradas, de forma segura sob concorrência entre processos.

### Limites obrigatórios

| Operação | Limite |
|---|---|
| Falhas de login por combinação conta/IP | 5 em 15 minutos |
| Tentativas de login por IP | 20 em 15 minutos |
| Solicitações de recuperação por e-mail | 3 por hora |
| Reenvio de verificação por e-mail | intervalo mínimo de 60 segundos e máximo de 3 por hora |
| Cadastro por IP | 5 por hora |
| Reautenticação para associação Google (usuário/IP) | 5 em 15 minutos |

- A contagem de falhas de login é incrementada para credenciais inválidas; o limite por IP é aplicado a todas as tentativas.
- Cadastro, recuperação e reenvio mantêm resposta pública neutra, sem confirmar se a conta/e-mail existe.
- Aplicar atrasos progressivos onde apropriado, sem bloqueio permanente da conta. Limites são temporários e expiram conforme a janela.
- As janelas e decisões de contagem devem usar tempo confiável do servidor/banco, não timestamps fornecidos pelo navegador.
- A limpeza de contadores expirados é controlada e indexada; a tabela não pode crescer indefinidamente.
- A tabela de rate limit é global de identidade, acessível ao runtime autorizado e sem acesso desnecessário ao worker.

## 3. Chaves e escopos

Separar os buckets por operação para impedir que um limite seja contornado ao alternar endpoints. Para login, usar chaves distintas para `(conta normalizada, IP)` e para `IP`; para recuperação e reenvio, usar o identificador pseudonimizado do e-mail; para cadastro, o IP pseudonimizado. A aplicação não grava endereço de e-mail ou endereço IP bruto na tabela de contadores.

## 4. Falhas e concorrência

A atualização precisa ser atômica: duas requisições simultâneas no limite não podem ambas consumir a última tentativa disponível. Quando o armazenamento do rate limit ou a leitura do contador estiver indisponível, operações de autenticação sensíveis falham de modo fechado (`503`; não ignoram silenciosamente o limite). A tentativa que gera `429` também é persistida antes da resposta, que inclui `Retry-After` sem expor a conta consultada. A tabela tem `ENABLE/FORCE ROW LEVEL SECURITY`; somente `vulpes_runtime` recebe grants/policy e o worker não recebe acesso.

## 5. Testes exigidos

Testar os limites e janelas exatos; concorrência com múltiplas conexões/processos no PostgreSQL; reset após expiração; combinação conta/IP; limites por IP; ausência de enumeração; HMAC/chaves sem PII; comportamento de falha de banco; limpeza de contadores expirados; atraso progressivo e ausência de bloqueio permanente. A integração PostgreSQL está incluída em `tests/api/test_postgres_migration_baseline.py` e deve ser executada pelo mantenedor com `M1_POSTGRES_TEST_URL`.
