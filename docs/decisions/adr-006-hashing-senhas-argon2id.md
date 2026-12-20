# ADR-006 — Hashing de senhas com Argon2id

- **Estado:** Implementado em M1.2.
- **Data:** 18/12/2026
- **Escopo:** armazenamento e verificação de credenciais locais. Não altera a política de produto AUTH-01.

## 1. Contexto

AUTH-01 exige Argon2id, senha de 12–128 caracteres, sem truncamento, sem armazenamento em texto puro e sem registro de senhas em logs. O serviço API já utiliza `cryptography` para outros recursos, portanto adicionar outra dependência criptográfica não era necessário.

## 2. Decisão

Usar a implementação Argon2id fornecida por `cryptography` e seu formato PHC (`derive_phc_encoded` / `verify_phc_encoded`). A dependência mínima da API passa a ser `cryptography>=45,<48`, faixa que contém as APIs PHC usadas pela implementação; a versão efetivamente resolvida permanece fixada pelo `uv.lock`.

Parâmetros iniciais:

| Parâmetro | Valor |
|---|---:|
| Memória | 65.536 KiB (64 MiB) |
| Iterações | 3 |
| Paralelismo (lanes) | 4 |
| Sal por senha | 16 bytes aleatórios |
| Saída | 32 bytes |

Cada senha recebe sal aleatório próprio. O PHC guarda algoritmo, versão, parâmetros, salt e derivação. Não existe salt global nem implementação criptográfica própria. Senhas fora de 12–128 caracteres são rejeitadas, sem truncamento.

## 3. Verificação e migração

A verificação utiliza `verify_phc_encoded`; credenciais ausentes ou PHC malformado retornam falha sem expor detalhes. Para contas sem senha local (por exemplo, contas Google), o login percorre uma derivação dummy para reduzir diferenças evidentes de tempo entre conta inexistente e conta sem credencial local.

A revisão `0003` permite `password_hash` nulo para não inventar credenciais. O login local só autentica conta ativa, verificada e com hash local válido.

## 4. Segurança operacional

- Nunca registrar senha, PHC, token de verificação/reset ou corpo de e-mail.
- Não retornar hash nem token em respostas públicas.
- A rotação de parâmetros pode ser feita em hash novo na próxima mudança de senha; futuras mudanças para rehash em login deverão ser registradas e testadas.
- `cryptography` deve permanecer em versão suportada dentro da faixa travada pelo `uv.lock`.

## 5. Testes

Cobertura em `tests/api/test_local_auth.py`: prefixo PHC Argon2id, verificação correta/incorreta/malformada, limites 12/128, armazenamento sem texto puro, login com estado verificado e anti-enumeração.
