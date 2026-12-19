# Threat model — Fase 1 Vulpeswork V1.2

- **Versão:** 1.2
- **Preparado em:** 08/12/2026
- **Estado:** análise de ameaças e controles exigidos para implementação futura; não é evidência de controles já presentes no runtime
- **Escopo:** identidade global, projetos privados, memberships, papéis, convites, times, governança, lifecycle, frontend, banco, storage e jobs
- **Referência de arquitetura:** [`especificacao-tecnica-fase-1-v1.2.md`](especificacao-tecnica-fase-1-v1.2.md)

## 1. Objetivo e método

A análise considera contas globais com memberships independentes em múltiplos projetos privados. O ativo crítico é a confidencialidade e integridade dos dados de cada Projeto, além da integridade de identidade, titularidade, papéis, integrações e sessões.

> Este threat model descreve ameaças, objetivos de controle e testes para a implementação futura da Fase 1. Mitigações descritas são requisitos de desenho/validação, não prova de que estejam ativas no código, banco, infraestrutura ou runtime atuais. Referências a RLS são controles candidatos: só se tornam parte da solução após ADR explícita; a autorização da Fase 1 não aprova RLS por si só.

Escala qualitativa:

- **Impacto:** Alto (H), Médio (M), Baixo (L).
- **Probabilidade antes dos controles:** Alta (A), Média (M), Baixa (B). É estimativa de desenho, não frequência medida.
- **Prioridade:** Crítica, Alta, Média ou Baixa, considerando impacto e probabilidade.

O modelo assume atacante externo autenticado ou não, usuário legítimo malicioso, membro removido, Guest, operador de infraestrutura comprometido ou worker com erro de escopo. O admin global não é considerado automaticamente confiável para ler conteúdo privado.

## 2. Ativos e fronteiras de confiança

| Ativo | Exemplo | Requisito de segurança |
|---|---|---|
| Identidade global | E-mail, hash de senha, identidade Google | Integridade, autenticação, associação segura e privacidade |
| Sessões | Cookie opaco, hash do token, expiração, revogação | Não reutilização, revogação e confidencialidade |
| Projeto | Nome, documentos, configurações, estado | Isolamento entre projetos e autorização por membership |
| Governança | Titularidade, Master, PO, flags | Integridade transacional, não repúdio e auditoria |
| Membership e grants | Papéis, Guest, TeamMembership | Privilégio mínimo e revogação imediata |
| Convites | Token, e-mail, papel/grants | Uso único, expiração, destinatário correto |
| Integrações | Jira, GitHub, credenciais | Segredos cifrados e escopos mínimos |
| Arquivos | Anexos, evidências, URLs temporárias | Antimalware, isolamento e autorização em cada download |
| Auditoria | Eventos de segurança e projeto | Integridade, completude útil e ausência de segredos |
| Jobs/cache | Outbox, worker, cache por projeto | Isolamento de contexto e idempotência |

Fronteiras de confiança:

1. Browser / frontend não confiável.
2. API autenticada e serviços de aplicação.
3. PostgreSQL, estratégia de isolamento definida por ADR (RLS é uma alternativa candidata) e credenciais de banco.
4. Object storage e serviços de antimalware.
5. Worker / outbox e filas.
6. Provedores externos (Google, Jira, GitHub e SMTP).
7. Administração global / bootstrap.

## 3. Registro de ameaças

| ID | Ameaça e cenário | Impacto | Probabilidade | Prioridade | Mitigação requerida | Teste de validação obrigatório |
|---|---|---:|---:|---:|---|---|
| TM-01 | **IDOR por Project ID:** usuário troca UUID na rota, header ou corpo e tenta ler projeto alheio | H | A | Crítica | Resolver conta de sessão, validar membership ativa e permissão por recurso em cada request; isolamento adicional no banco conforme ADR (RLS somente se adotada); nunca autorizar por ID recebido | Usuário de A tenta GET/PATCH/DELETE de recursos B com UUID válido e aleatório; todas as tentativas negadas sem metadados de B |
| TM-02 | **Acesso cruzado entre projetos por consulta:** repository esquece filtro ou join liga registros de projetos diferentes | H | M | Crítica | Repositories recebem ProjectContext explícito; FKs compostas com project_id; mecanismo de isolamento no banco definido por ADR (policies RLS `USING`/`WITH CHECK` somente se adotadas); code review e testes de query | Remover filtro na query de teste e provar que a estratégia de isolamento aprovada continua bloqueando; se RLS for adotada, provar também as policies; tentar inserir FK cruzada entre Projects |
| TM-03 | **Escalada de privilégios:** usuário altera `role`, `scope`, grants ou `is_master` no payload/cliente | H | M | Crítica | DTOs não aceitam campos de autorização; role changes somente por use case Master autorizado; backend deriva actor/context; constraints e auditoria | Enviar campos extras/roles no cadastro, patch e convite; verificar 422/403 e estado DB inalterado |
| TM-04 | **Abuso de Guest:** Guest usa endpoint sem grant, explora wildcard ou acessa auditoria completa | H | M | Alta | Deny-by-default; allowlist de `resource/action`; validar grant em service e, se a ADR adotar RLS, também no mecanismo de banco; nunca assumir permissão por pertencer à Comunidade | Para cada item da matriz Guest, testar permitido com grant e negado sem grant; tentar criar/alterar próprio grant e administrar time/membership |
| TM-05 | **Convite adulterado ou forjado:** atacante altera papel, project_id ou e-mail do convite | H | M | Alta | Token aleatório de alta entropia, apenas hash no banco, conteúdo de convite server-side, assinatura/lookup por hash e validação do destinatário | Alterar token, email, role e project_id; todas falham e não criam membership |
| TM-06 | **Reuso de convite / replay:** token aceito duas vezes ou usado depois de revogado/expirado | M/H | M | Alta | Convite 7 dias, uso único, lock transacional, `accepted_at`/`revoked_at`, reenvio invalida token anterior, rate limit | Duas aceitações concorrentes do mesmo token resultam em exatamente uma membership e um aceite bem-sucedido; replay posterior falha |
| TM-07 | **Confusão de destinatário:** token encaminhado é aceito por conta com e-mail diferente | H | M | Alta | Exigir e-mail verificado coincidente com o convite; autenticação da conta; não permitir alterar destinatário em aceite | Aceitar convite com outra conta e com e-mail não verificado; não criar membership |
| TM-08 | **Roubo/fixação de sessão:** token/cookie exposto, sessão não rotacionada ou não revogada | H | M | Crítica | Cookie `HttpOnly`, `Secure`, política SameSite; sessão opaca e hash no DB; CSRF; rotação/revogação e expiração; HTTPS obrigatório | Verificar flags do cookie; logout/reset revoga; token antigo não autentica; CSRF e session fixation são recusados |
| TM-09 | **Enumeração e brute force:** atacante descobre contas ou tenta senhas/tokens em escala | M/H | A | Alta | Rate limit por IP/e-mail/device; backoff progressivo; mensagens neutras; métricas sem expor e-mail; MFA futura se aprovada | Comparar mensagens/tempos de login/forgot para conta existente/inexistente; testar limites e janela de bloqueio |
| TM-10 | **Account takeover por linking OIDC:** atacante liga Google controlado a conta por coincidência de e-mail | H | M | Crítica | Validar `iss`, `aud`, `sub`, `state`, `nonce`, PKCE e `email_verified`; linking exige sessão/prova de controle e reautenticação; unique identity | Tentar link com e-mail não verificado, issuer/audience/nonce/state adulterado e identity já usada |
| TM-11 | **Revogação incompleta de membership:** removido mantém acesso via JWT/cache/URL assinada/job | H | M | Crítica | Sessão de aplicação revalidada; autorização por request; invalidar cache e capabilities; URLs curtas; jobs checam estado/ator; revogação transacional | Remover usuário e imediatamente reutilizar cookie, cache key, URL e job pendente; nenhum dado novo deve ser acessível |
| TM-12 | **Acesso indevido a anexos:** IDOR no storage ou URL permanente reutilizada | H | M | Alta | Storage por projeto; autorização antes de emitir URL; URL temporária curta; objeto em quarentena; scan antimalware; não usar nome de arquivo como chave | Trocar project_id/storage_key, usar URL expirada, arquivo em quarentena ou rejeitado; download bloqueado |
| TM-13 | **Vazamento por cache:** cache global usa somente chave do endpoint ou ID do ticket | H | M | Alta | Cache key inclui project_id e, quando aplicável, user/permission revision; invalidar em alteração de grants e membership; evitar conteúdo privado em cache compartilhado | Repetir mesma consulta alternando A/B e usuário; assert de nenhum byte/metadado de A em B |
| TM-14 | **Concorrência em governança:** duas transações criam Master/PO ou transferem titularidade simultaneamente | H | M | Crítica | Lock de Project (`FOR UPDATE`), índices parciais únicos, validação final na transação e event log; idempotency key em comandos | Teste paralelo cria dois Masters/POs e duas transferências; somente uma operação válida deve concluir |
| TM-15 | **Abuso de recuperação de Master:** titular malicioso tenta tomar controle ou recuperação usada sem evidência | H | M | Crítica | Separar fluxo excepcional da transferência normal; verificação reforçada, espera e notificações definidas, titular como iniciador conforme decisão, auditoria; admin global sem acesso automático | Tentar bypass sem step-up, por não titular, repetidamente, ou usando transferência comum; nenhuma recuperação indevida |
| TM-16 | **Confusão entre ausência de PO e `governance_limited`:** sistema bloqueia todo trabalho ou libera operação que depende do PO | M/H | M | Alta | Estado de PO separado; manter trabalho já autorizado e bloquear apenas operações PO-dependent; testes de transição | Simular PO ausente após ativação: tarefa autorizada continua; endpoint que exige decisão do PO retorna bloqueio explícito; não emitir estado Master-limited |
| TM-17 | **Administração global como bypass:** suporte/admin global lista dados ou mensagens privadas de projetos | H | M | Alta | Permissões globais limitadas a account/service health; sem endpoints de leitura universal; acesso excepcional futuro, se aprovado, just-in-time, justificado e auditado | Admin global tenta consultar projeto, mensagem, arquivo e export; receber 403 e não gerar payload privado |
| TM-18 | **Worker sem escopo ou contexto herdado:** job processa dados de todos os projetos ou reutiliza context de conexão | H | M | Crítica | Job carrega project_id; worker seta contexto transaction-local; role mínima; não usar policy ampla `USING(true)` em tabelas de negócio; idempotência | Job A tenta selecionar/alterar B; executar jobs sequenciais A/B na mesma pool; provar reset do contexto |
| TM-19 | **Bootstrap permanente ou inseguro:** endpoint de bootstrap cria Master/admin depois da instalação inicial | H | M | Alta | Token bootstrap forte, hash/constante-time, validade/uso único, janela controlada, desligamento após conclusão, audit; role global sem acesso a conteúdo | Tentar segundo bootstrap, token errado/expirado e bootstrap sem configuração; rejeição sem criar conta privilegiada |
| TM-20 | **Vazamento por logs/telemetria:** headers, tokens, OIDC codes, credenciais ou payload privado aparecem em log | H | M | Alta | Redaction central, allowlist de metadata, parâmetros SQL ocultos, request ID sem PII; Uvicorn access log desabilitado; Nginx registra `$uri` sem query/Referer; callback sempre redireciona para URL limpa e usa no-store/no-referrer | Injetar token/senha em requests, provocar callback OIDC inválido e verificar logs, traces, redirect, mensagens e histórico por ausência dos valores |
| TM-21 | **Integração cross-project:** credencial de Jira/GitHub conectada em um projeto é usada por outro | H | M | Alta | Separar connection e binding; validar binding/project no use case; segredos cifrados; scopes mínimos; audit de writes | Reusar `connection_id` trocando project_id/repository id; API recusa operação sem binding autorizado |
| TM-22 | **Replay de requests sensíveis:** reenvio de transferência, convite, restore ou bootstrap causa side effects duplicados | M/H | M | Alta | Operações idempotentes onde possível, nonce/idempotency key para writes externas, estados de transição e lock | Repetir request com mesma chave e após timeout; garantir um único efeito e auditoria correlacionada |

## 4. Controles transversais

### 4.1 Banco e autorização

- Runtime DB role sem privilégios administrativos nem ownership indevido das tabelas; ausência de `BYPASSRLS` é requisito adicional somente se a ADR adotar RLS.
- `FORCE ROW LEVEL SECURITY` em tabelas de dados por projeto, se ADR aprovar RLS.
- Projeto derivado de rota/contexto, validado contra membership ativa.
- Se RLS for adotada, contexto transaction-local; nunca armazenado na conexão de forma persistente. Em qualquer estratégia, o contexto de projeto deve ser validado e não pode vazar entre transações.
- FKs compostas para garantir que Project, Community, Team, Membership, Invite e Grant pertençam ao mesmo projeto.
- Mutação de role, titularidade, aceite e lifecycle executada em transação com concorrência controlada.

### 4.2 Segredos e provedores

- Segredos fora de Git, imagem e documentação; variáveis `.env` só local ou secret manager.
- Credenciais de integração cifradas com keyring rotacionável; chaves não no banco.
- OIDC validado por biblioteca madura; não implementar validação JWT manual.
- Timeout, retry, circuit breaker e rate limit em provedores externos sem duplicar writes.

### 4.3 Arquivos e conteúdo

- MIME detectado por conteúdo, extensão como sinal complementar.
- Tamanho máximo e quota por projeto; limites devem ser configurados antes do módulo que permite upload.
- Quarentena até scan aprovado.
- Chave de objeto não previsível; URL assinada apenas após autorização; sem URL pública persistente.

### 4.4 Operação

- CI com testes unitários, integração PostgreSQL, migrations fresh/upgrade e provas do mecanismo de isolamento aprovado (testes RLS somente se adotada), lint/typecheck/build e secret scan.
- Logs com correlação e redaction.
- Alertas para falha de login abusiva, convite repetidamente inválido, mudanças de titularidade/roles e suspeita de acesso cross-project.
- Backup e restauração testados; backup não substitui autorização no runtime.

## 5. Riscos residuais e decisões pendentes

| Assunto | Risco residual | Gate para implementação |
|---|---|---|
| RLS híbrido | Contexto incorreto ou role com bypass pode comprometer todas as políticas | ADR de isolamento, modelo de roles e testes reais com PostgreSQL |
| Expiração de sessão e reset | Valores aprovados precisam ser aplicados sem erro em todas as rotas | Testar idle 12 h, absoluto 7 dias, verificação 24 h, reset 30 min, revogação e replay no M1 |
| Rate limit | Limites aprovados podem ser contornados por concorrência ou múltiplos processos | Persistência PostgreSQL atômica, teste multi-conexão e validação dos limites AUTH-01 no M1 |
| Recuperação de Master | Parâmetros de inatividade/espera ainda precisam de proposta e aprovação | Gate M4, antes de habilitar o fluxo |
| Auditoria e retenção | Prazo de retenção/exportação definitiva ainda não definido | Definir antes de produção e lifecycle definitivo |
| RLS para worker/outbox | Jobs sistêmicos podem precisar atuar sobre vários projetos | Desenhar autorização por job, principal e projeto; sem policy global ampla |
| GitHub App | Escopos e eventos ainda sem decisão técnica final | Gate Fase 5; a Fase 1 só prepara separação de bindings/segredos |

## 6. Gate de segurança da Fase 1

A Fase 1 não deve ser considerada pronta se existir qualquer vulnerabilidade aberta TM-01, TM-02, TM-03, TM-08, TM-10, TM-11, TM-14, TM-15, TM-17 ou TM-18. Para as demais, risco residual deve ser documentado, classificado e aceito explicitamente pelo mantenedor.

Este threat model é uma análise de projeto. Ele não afirma que os controles foram implementados, que o sistema passou por pentest ou que existe certificação de segurança.
