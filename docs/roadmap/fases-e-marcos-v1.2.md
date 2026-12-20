# Roadmap e marcos — Vulpeswork V1.2

- **Versão:** 1.2
- **Data:** 08/12/2026
- **Natureza:** roadmap de escopo e dependências, sem datas de calendário.

## 1. Princípios

- A ordem é orientada por dependências, não por estimativa de duração.
- A Fase 1 entrega fundação multi-projeto e governança, não a plataforma completa.
- Fases posteriores permanecem no roadmap e não devem ser antecipadas por conveniência técnica.
- Cada milestone precisa de critérios de aceite, testes, segurança e documentação.
- Decisões pendentes são gates para o bloco correspondente, não motivo para apagar requisitos aprovados.

## 2. Fases

**Estado em 17/12/2026:** Fase 0 concluída; Pré-Fase 1 concluída e aprovada; Fase 1 autorizada pelo mantenedor. M1 está em execução: M1.0 validado localmente e M1.1 implementado na cópia de trabalho, aguardando validação PostgreSQL específica do mantenedor. O CI completo é checkpoint de encerramento da Fase 1, não gate entre milestones. A autorização da Fase 1 não autoriza as Fases 2–8 nem aprova automaticamente M2–M8; executar e aceitar um milestone por vez.

| Fase | Escopo principal | Resultado esperado | Dependências centrais |
|---|---|---|---|
| 0 — Preparação | Reorganização estrutural, arquitetura, tokens, documentação | Baseline técnica pós-Fase 0 | concluída conforme confirmação do mantenedor; evidência histórica preservada |
| 1 — Fundação multi-projeto | Conta global, auth, projetos privados, titularidade, papéis, membership, teams, Guest, Comunidade 1:1, auditoria, isolamento, lifecycle | Projetos privados operáveis com autorização e governança | **Autorizada em 17/12/2026; M1 em execução (M1.0 validado; M1.1 implementado e em validação).** Gates próprios por milestone; CI completo no encerramento da Fase 1; D-08 somente antes do fluxo excepcional em M4 |
| 2 — Jira e tarefas | Jira Cloud, tickets, atribuição, execução, revisão e aprovação | Fluxo de trabalho integrado e rastreável | Fase 1, D-09, contrato Jira, sincronização |
| 3 — Homepage e planejamento | Homepage customizável, Meu Trabalho, calendário, documentação | Navegação e contexto de projeto | Fase 1; dados Jira da Fase 2 onde necessários |
| 4 — Comunicação | Comunidade, canais, mensagens, notificações, e-mail | Comunicação escrita centralizada | Fase 1, D-10 e D-13 |
| 5 — GitHub | Vários repositórios, eventos, PRs, geradores e validações | Rastreabilidade e ações autorizadas sobre código | Fase 1, Fase 2, D-12 |
| 6 — Alertas e automações | Alertas avançados, deduplicação, regras, Project Health | Prevenção e resposta a problemas | Eventos das Fases 2, 4 e 5 |
| 7 — Analytics e gestão | Dashboards, templates, capacidade, decisões, releases, busca | Análise e gestão avançadas | Dados das Fases 2, 5 e 6; D-14 |
| 8 — Inteligência e expansão | Assistente, VS Code, mobile/PWA, integrações adicionais | Expansão com ações autorizadas | Segurança e contratos de todas as fases anteriores |

## 3. Mapa de fases e dependências

```mermaid
flowchart TD
    F0[Fase 0\nPreparação e arquitetura] --> F1[Fase 1\nFundação multi-projeto]
    F1 --> F2[Fase 2\nJira e workflow de tarefas]
    F1 --> F3[Fase 3\nHomepage, calendário e documentação]
    F1 --> F4[Fase 4\nComunicação e notificações]
    F2 --> F3
    F2 --> F5[Fase 5\nGitHub e ferramentas]
    F2 --> F6[Fase 6\nAlertas e automações]
    F4 --> F6
    F5 --> F6
    F2 --> F7[Fase 7\nDashboards e gestão avançada]
    F5 --> F7
    F6 --> F7
    F3 --> F8[Fase 8\nAssistente e expansão]
    F4 --> F8
    F5 --> F8
    F6 --> F8
    F7 --> F8
```

As dependências indicam ordem lógica; não exigem que toda fase anterior esteja concluída integralmente se houver módulos independentes com contratos estáveis, desde que o mantenedor aprove a estratégia.

## 4. Milestones da Fase 1

A Fase 1 está autorizada e permanece dividida em oito milestones, executados e aprovados gradualmente. M1 está em execução; a autorização não aprova M2–M8 em bloco:

1. **M1 — Identidade e autenticação.** Conta global, cadastro, login e-mail/senha, Google OIDC, verificação, recuperação, sessões e revogação.
2. **M2 — Projetos, titularidade e comunidade.** Project privado, criador, titular, flags, estados draft/active e Community 1:1; Jira é opcional para criação/ativação.
3. **M3 — Membership, papéis e convites.** Master/PO/Dev/Guest, papel único por projeto, convites sete dias/uso único/revogação/reenvio e grants Guest individuais.
4. **M4 — Transferências e governança.** Transferência de titularidade para membro ativo com aceite, transferência Master, `governance_limited`, PO missing, Solo e recuperação excepcional conforme D-08.
5. **M5 — Times e permissões.** Team diretamente no Project, memberships múltiplas, política Guest e autorização por recurso.
6. **M6 — Ciclo de vida do projeto.** Arquivamento, exclusão lógica e restauração, sem purga automática.
7. **M7 — Segurança, isolamento e auditoria.** Prova de isolamento por Project, controles de segurança, auditoria, bootstrap e testes negativos.
8. **M8 — Seleção e troca de projetos no frontend.** Contexto ativo, lista autorizada, troca segura e estados de acesso.

A especificação completa de objetivo, dependências, escopo funcional/técnico, entidades, endpoints, interfaces, testes, aceite, bloqueios e evidências está em [`milestones-fase-1-v1.2.md`](milestones-fase-1-v1.2.md).

## 5. Gate de saída da Fase 1

- Todas as contas e memberships têm invariantes demonstradas por testes.
- Não existe acesso cruzado entre projetos por ID, cache, anexos ou endpoints.
- Transferências são atômicas, auditadas e respeitam aceite/elegibilidade definidos.
- As flags independentes respeitam as cardinalidades aprovadas: ausência de Master obrigatório aplica `governance_limited`; ausência de Master opcional é permitida; PO opcional admite zero ou um; criação com PO obrigatório segue DEC-039; ausência de PO após ativação gera estado próprio (D-03).
- Modo Solo não amplia privilégios silenciosamente e registra dispensa de revisão independente.
- Guest só acessa ações concedidas explicitamente.
- Comunidade é criada exatamente uma vez por projeto.
- Ciclo de vida respeita titularidade e política de retenção aprovada.
- Bootstrap e administração global não fornecem bypass ao conteúdo privado.
- Testes de segurança, integração, migração, frontend, CI e documentação passam no commit candidato.

## 6. Próximas decisões a fechar

O registro [`../decisions/registro-decisoes-produto-v1.2.md`](../decisions/registro-decisoes-produto-v1.2.md) é a fonte única de pendências. As decisões de produto D-01/D-02, D-03, D-05, D-06, D-07, D-15, D-16 e D-17 estão aprovadas e devem ser tratadas como requisitos, não gates em aberto. Fechar AUTH-01 e AUTH-02 em M1; os gates de M2 e M3 antes dos respectivos milestones; D-08 somente em M4, antes de expor a recuperação excepcional de Master. D-10 (provedor SMTP, limites e quotas) deve estar fechado antes do uso correspondente em produção, sem bloquear a preparação documental de M1. Outras decisões D-09 a D-14 pertencem aos recursos/fases indicados no registro, sem reabrir o que já foi aprovado.
