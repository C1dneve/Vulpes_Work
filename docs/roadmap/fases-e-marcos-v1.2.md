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

| Fase | Escopo principal | Resultado esperado | Dependências centrais |
|---|---|---|---|
| 0 — Preparação | Reorganização estrutural, arquitetura, tokens, documentação | Baseline técnica pós-Fase 0 | concluída conforme confirmação do mantenedor; evidência histórica preservada |
| 1 — Fundação multi-projeto | Conta global, auth, projetos privados, titularidade, papéis, membership, teams, Guest, Comunidade 1:1, auditoria, isolamento, lifecycle | Projetos privados operáveis com autorização e governança | Decisões D-01 a D-08, D-15, D-16 e D-17 nos blocos aplicáveis |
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

1. **M1 — Contratos de identidade:** conta global, cadastro, login, sessão, verificação, recuperação e associação Google.
2. **M2 — Modelo de projeto:** projeto privado, criador, titular, flags de governança, criação em rascunho quando houver Master ativo sem PO obrigatório distinto, PO único quando não houver Master ativo e Comunidade 1:1 também no rascunho.
3. **M3 — Membership e papéis:** Master, PO, Dev, Guest, convite, aceite, papel único por projeto, regras de obrigatoriedade.
4. **M4 — Transferências e exceções:** transferência Master, titularidade separada, `governance_limited`, Modo Solo.
5. **M5 — Times e acesso:** times, membership múltipla, Guest grants e autorização por recurso/projeto.
6. **M6 — Ciclo de vida:** arquivamento, exclusão, restauração e retenção conforme decisões aprovadas.
7. **M7 — Segurança e auditoria:** isolamento, administração global separada, eventos auditáveis, bootstrap seguro e testes negativos.
8. **M8 — Experiência de fundação:** seleção/troca de projeto, contexto ativo e estados de acesso.

## 5. Gate de saída da Fase 1

- Todas as contas e memberships têm invariantes demonstradas por testes.
- Não existe acesso cruzado entre projetos por ID, cache, anexos ou endpoints.
- Transferências são atômicas, auditadas e respeitam aceite/elegibilidade definidos.
- As flags independentes respeitam as cardinalidades aprovadas: ausência de Master obrigatório após ativação aplica `governance_limited`; ausência de Master opcional é permitida; criação com PO obrigatório segue DEC-039. A perda/inatividade de PO depois da ativação depende do fechamento de D-03.
- Modo Solo não amplia privilégios silenciosamente e registra dispensa de revisão independente.
- Guest só acessa ações concedidas explicitamente.
- Comunidade é criada exatamente uma vez por projeto.
- Ciclo de vida respeita titularidade e política de retenção aprovada.
- Bootstrap e administração global não fornecem bypass ao conteúdo privado.
- Testes de segurança, integração, migração, frontend, CI e documentação passam no commit candidato.

## 6. Próximas decisões a fechar

Use o registro [`../decisions/registro-decisoes-produto-v1.2.md`](../decisions/registro-decisoes-produto-v1.2.md) como fonte única para pendências. Para a Fase 1, os gates principais são D-01, D-02, D-03, D-05 a D-08, D-15, D-16 e D-17, conforme os recursos que serão habilitados. D-04 foi resolvido por DEC-039. Não usar decisões posteriores como desculpa para adiar a especificação do que já está aprovado.
