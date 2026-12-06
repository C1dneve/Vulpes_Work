import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { ChartCard, DonutChart, HorizontalBars, LineChart, StackedBars } from '../../../shared/components/DashboardCharts'
import { StatusPill } from '../../../shared/components/StatusPill'
import { api, type Assignment, type Community, type Session } from '../../../shared/api/api'
import { Icon } from '../../../shared/components/Icon'

type Props = { session: Session; onLogout: () => void }
type Project = { id: string; community_id: string; name: string; jira_project_key?: string | null; team_ids: string[] }
type Integration = {
  id: string; provider: 'jira' | 'github'; display_name: string; status: string
  credential_configured: boolean; enabled: boolean; last_sync_at?: string | null
}
type NavItem = { label: string; href: string; icon: Parameters<typeof Icon>[0]['name'] }

const navMain: NavItem[] = [
  { label: 'Visão geral', href: '#overview', icon: 'grid' },
  { label: 'Projetos', href: '#projects', icon: 'folder' },
  { label: 'Meu trabalho', href: '#tasks', icon: 'check-square' },
  { label: 'Kanban', href: '#tasks', icon: 'columns' },
]
const navManage: NavItem[] = [
  { label: 'Analytics', href: '#analytics', icon: 'chart' },
  { label: 'Integrações', href: '#integrations', icon: 'plug' },
  { label: 'Equipe e acessos', href: '#governance', icon: 'users' },
]

const demoTrend = [
  { name: 'Concluídas', color: '#36b57a', values: [2, 3, 4, 5, 7, 9, 12] },
  { name: 'Em andamento', color: '#6b4bd3', values: [7, 8, 10, 10, 11, 10, 9] },
  { name: 'Bloqueadas', color: '#e17b73', values: [2, 2, 1, 2, 1, 1, 1] },
]
const demoWorklogs = [
  { name: 'Horas registradas', color: '#4b8bd7', values: [5, 7, 4, 8, 6, 10, 8] },
  { name: 'Estimativa diária', color: '#b7a7e8', values: [6, 6, 6, 6, 6, 6, 6] },
]
const demoStatus = [
  { label: 'Concluídas', value: 12, color: '#36b57a' },
  { label: 'Em andamento', value: 9, color: '#6b4bd3' },
  { label: 'Aguardando revisão', value: 4, color: '#e7ae57' },
  { label: 'Bloqueadas', value: 1, color: '#e17b73' },
]
const demoDevelopers = [
  { label: 'Marina', values: [5, 2, 1] },
  { label: 'Samuel', values: [4, 3, 1] },
  { label: 'Guilherme', values: [3, 2, 2] },
  { label: 'Pamela', values: [3, 1, 1] },
]
const taskColors = [
  { name: 'Concluídas', color: '#36b57a' },
  { name: 'Em andamento', color: '#6b4bd3' },
  { name: 'Em revisão', color: '#e7ae57' },
]
const demoCommits = [
  { label: 'Marina', values: [7, 2] },
  { label: 'Samuel', values: [5, 3] },
  { label: 'Guilherme', values: [4, 4] },
  { label: 'Pamela', values: [3, 2] },
]
const commitColors = [
  { name: 'Entregues', color: '#36b57a' },
  { name: 'Em branch', color: '#a78bda' },
]

function formatDate(value?: string | null) {
  if (!value) return 'Sem atualização registrada'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Sem atualização registrada'
  return date.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short' })
}

function stateLabel(value: string) {
  const labels: Record<string, string> = {
    draft: 'Rascunho', assigned: 'Atribuída', in_progress: 'Em andamento', in_review: 'Em revisão',
    approved: 'Aprovada', changes_requested: 'Ajustes solicitados', completed: 'Concluída', cancelled: 'Cancelada',
  }
  return labels[value] || value.replaceAll('_', ' ')
}

function scrollToIntegrations() {
  document.getElementById('integrations')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

export function DashboardPage({ session, onLogout }: Props) {
  const [communities, setCommunities] = useState<Community[]>([])
  const [assignments, setAssignments] = useState<Assignment[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [integrations, setIntegrations] = useState<Integration[]>([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [communityName, setCommunityName] = useState('')
  const [integrationProvider, setIntegrationProvider] = useState<'jira' | 'github'>('jira')
  const [integrationName, setIntegrationName] = useState('Jira do piloto')
  const [creating, setCreating] = useState(false)

  const refresh = useCallback(async () => {
    setError('')
    try {
      const [c, p, a, i] = await Promise.all([
        api<Community[]>('/communities', session),
        api<Project[]>('/projects', session),
        api<Assignment[]>('/assignments?limit=100', session),
        api<Integration[]>('/integrations', session),
      ])
      setCommunities(c); setProjects(p); setAssignments(a); setIntegrations(i)
    } catch (err) { setError(err instanceof Error ? err.message : 'Falha ao carregar dados') }
    finally { setLoading(false) }
  }, [session])

  useEffect(() => { void refresh() }, [refresh])

  const counts = useMemo(() => ({
    total: assignments.length,
    inProgress: assignments.filter(item => ['assigned', 'in_progress'].includes(item.state)).length,
    completed: assignments.filter(item => item.state === 'completed').length,
    review: assignments.filter(item => item.state === 'in_review' || item.state === 'approved').length,
  }), [assignments])

  const filteredAssignments = useMemo(() => {
    const query = search.trim().toLocaleLowerCase('pt-BR')
    if (!query) return assignments
    return assignments.filter(item => `${item.jira_issue_key} ${item.title} ${stateLabel(item.state)}`.toLocaleLowerCase('pt-BR').includes(query))
  }, [assignments, search])

  async function createCommunity(event: FormEvent) {
    event.preventDefault(); setMessage(''); setError('')
    try {
      await api('/communities', session, { method: 'POST', body: JSON.stringify({ name: communityName }) })
      setCommunityName(''); setMessage('Comunidade criada. Para operar nela, um papel Master deverá ser vinculado explicitamente.')
      await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Falha ao criar Comunidade') }
  }

  async function createIntegration(event: FormEvent) {
    event.preventDefault(); setMessage(''); setError(''); setCreating(true)
    try {
      await api('/integrations', session, { method: 'POST', body: JSON.stringify({ provider: integrationProvider, display_name: integrationName }) })
      setMessage(`${integrationProvider === 'jira' ? 'Jira' : 'GitHub'} de demonstração criado. Esta versão usa adaptador fake e não consome credenciais reais.`)
      await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Falha ao criar integração') }
    finally { setCreating(false) }
  }

  async function sync(id: string) {
    setMessage(''); setError('')
    try {
      const result = await api<{ items_seen: number; mode: string }>(`/integrations/${id}/sync`, session, { method: 'POST' })
      setMessage(`Sincronização ${result.mode}: ${result.items_seen} itens processados pelo adaptador de demonstração.`)
      await refresh()
    } catch (err) { setError(err instanceof Error ? err.message : 'Falha na sincronização') }
  }

  async function logout() {
    try { await api('/auth/logout', session, { method: 'POST' }) } finally { onLogout() }
  }

  const connectedProviders = new Set(integrations.map(item => item.provider))
  const identity = session.user_email.split('@')[0] || 'Usuário'
  const initials = identity.split(/[._-]/).filter(Boolean).slice(0, 2).map(part => part[0].toUpperCase()).join('') || 'VW'

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#overview" aria-label="Vulpes Work início">
        <span className="brand-mark"><span>V</span></span>
        <span className="brand-name">Vulpes <b>Work</b></span>
        <span className="brand-chevron">⌄</span>
      </a>
      <div className="workspace-switcher">
        <span className="workspace-avatar">{initials.slice(0, 1)}</span>
        <span><b>Organização atual</b><small>ID · {session.organization_id.slice(0, 8)}</small></span>
        <span className="switcher-dots">•••</span>
      </div>
      <div className="sidebar-search"><Icon name="search"/><input aria-label="Buscar" placeholder="Buscar no workspace" value={search} onChange={event => setSearch(event.target.value)} /></div>
      <nav className="sidebar-nav">
        <span className="nav-caption">WORKSPACE</span>
        {navMain.map(item => <a key={item.label} className={item.label === 'Visão geral' ? 'nav-link active' : 'nav-link'} href={item.href}><Icon name={item.icon}/><span>{item.label}</span>{item.label === 'Meu trabalho' && counts.total > 0 && <small>{counts.total}</small>}</a>)}
        <span className="nav-caption nav-caption-spaced">ANÁLISE E GESTÃO</span>
        {navManage.map(item => <a key={item.label} className="nav-link" href={item.href}><Icon name={item.icon}/><span>{item.label}</span>{item.label === 'Integrações' && <i className="nav-indicator" />}</a>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="sidebar-help"><span className="help-icon"><Icon name="life-buoy"/></span><div><b>Precisa de ajuda?</b><small>Consulte a documentação</small></div><Icon name="arrow-up-right"/></div>
        <button className="profile-button" onClick={() => void logout()}>
          <span className="profile-avatar">{initials}</span><span className="profile-meta"><b>{identity}</b><small>{session.user_email}</small></span><Icon name="logout"/>
        </button>
      </div>
    </aside>

    <main className="main-content">
      <header className="topbar">
        <div className="breadcrumbs"><span>Workspace</span><Icon name="chevron-right"/><b>Visão geral</b></div>
        <div className="topbar-actions">
          <span className="system-status"><i /> Ambiente de teste</span>
          <button className="icon-button" aria-label="Atualizar dados" title="Atualizar dados" onClick={() => void refresh()}><Icon name="refresh"/></button>
          <button className="avatar-button" title={session.user_email}>{initials}</button>
          <button className="primary-button" onClick={scrollToIntegrations}><Icon name="plus"/> Nova integração</button>
        </div>
      </header>

      <div className="page-intro" id="overview">
        <div><p className="eyebrow">PAINEL DA ORGANIZAÇÃO</p><h1>Visão geral</h1><p className="page-subtitle">Acompanhe entregas, atribuições e saúde das integrações em um só lugar.</p></div>
        <div className="intro-date"><span className="date-icon"><Icon name="calendar"/></span><span><small>PERÍODO DE ANÁLISE</small><b>Últimos 7 dias</b></span></div>
      </div>

      {error && <div className="notice notice-error"><Icon name="alert-circle"/>{error}</div>}
      {message && <div className="notice"><Icon name="check-circle"/>{message}</div>}

      <section className="metric-grid" aria-label="Indicadores da Organização">
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-violet"><Icon name="layers"/></span><span className="metric-context">VULPES WORK</span></div><span className="metric-label">Atribuições</span><strong>{loading ? '—' : counts.total}</strong><small>{loading ? 'Carregando dados…' : 'No escopo permitido'}</small><div className="metric-spark spark-violet"><span style={{ height: '28%' }}/><span style={{ height: '42%' }}/><span style={{ height: '35%' }}/><span style={{ height: '57%' }}/><span style={{ height: '49%' }}/><span style={{ height: '76%' }}/><span style={{ height: '64%' }}/></div></article>
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-blue"><Icon name="activity"/></span><span className="metric-context">EM EXECUÇÃO</span></div><span className="metric-label">Em andamento</span><strong>{loading ? '—' : counts.inProgress}</strong><small>Atribuídas ou em execução</small><div className="metric-spark spark-blue"><span style={{ height: '55%' }}/><span style={{ height: '43%' }}/><span style={{ height: '66%' }}/><span style={{ height: '48%' }}/><span style={{ height: '75%' }}/><span style={{ height: '61%' }}/><span style={{ height: '82%' }}/></div></article>
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-green"><Icon name="check-circle"/></span><span className="metric-context">ENTREGAS</span></div><span className="metric-label">Concluídas</span><strong>{loading ? '—' : counts.completed}</strong><small>Confirmadas no Vulpes Work</small><div className="metric-spark spark-green"><span style={{ height: '24%' }}/><span style={{ height: '34%' }}/><span style={{ height: '47%' }}/><span style={{ height: '38%' }}/><span style={{ height: '64%' }}/><span style={{ height: '74%' }}/><span style={{ height: '92%' }}/></div></article>
        <article className="metric-card"><div className="metric-top"><span className="metric-icon icon-amber"><Icon name="clock"/></span><span className="metric-context">REVISÃO</span></div><span className="metric-label">Aguardando revisão</span><strong>{loading ? '—' : counts.review}</strong><small>Aprovadas ou em fila de revisão</small><div className="metric-spark spark-amber"><span style={{ height: '76%' }}/><span style={{ height: '58%' }}/><span style={{ height: '68%' }}/><span style={{ height: '44%' }}/><span style={{ height: '60%' }}/><span style={{ height: '38%' }}/><span style={{ height: '50%' }}/></div></article>
      </section>

      <div className="demo-notice"><span><Icon name="sparkles"/> Prévia visual dos indicadores</span><p>Os indicadores de Sprint e os gráficos históricos abaixo usam dados demonstrativos para você avaliar o layout. Eles ainda não representam uma sincronização real Jira/GitHub.</p></div>

      <section className="legacy-kpi-row" aria-label="Indicadores de demonstração">
        <article className="legacy-kpi"><small>STORY POINTS</small><b>42 / 68</b><span>Concluídos / planejados</span></article>
        <article className="legacy-kpi"><small>ESTIMADO × REGISTRADO</small><b>96h / 81h</b><span>Horas de trabalho</span></article>
        <article className="legacy-kpi"><small>ATRASADAS</small><b>3</b><span>Prazo vencido</span></article>
        <article className="legacy-kpi"><small>INATIVAS</small><b>2</b><span>Sem atividade recente</span></article>
      </section>

      <section className="overview-grid">
        <ChartCard title="Progresso da Sprint" subtitle="Evolução diária de issues por status" action={<button className="text-action" onClick={() => document.getElementById('analytics')?.scrollIntoView({ behavior: 'smooth' })}>Ver análises <Icon name="arrow-right"/></button>}>
          <LineChart series={demoTrend} labels={['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']} fillFirst />
        </ChartCard>
        <ChartCard title="Distribuição por status" subtitle="Visão demonstrativa das entregas">
          <DonutChart segments={demoStatus} centerValue="26" centerLabel="issues" />
        </ChartCard>
        <ChartCard title="Resumo da Sprint" subtitle="Sprint atual · exemplo de acompanhamento" className="sprint-summary-card">
          <div className="sprint-title-row"><div><b>VUL · Sprint 08</b><small>01 dez — 12 dez 2026</small></div><span className="soft-pill purple-pill">Em andamento</span></div>
          <div className="sprint-completion"><strong>68%</strong><span>da meta concluída</span></div>
          <div className="progress-track"><i style={{ width: '68%' }} /></div>
          <div className="sprint-stats"><div><i className="dot-green"/><span>Concluídas</span><b>17</b></div><div><i className="dot-violet"/><span>Em andamento</span><b>7</b></div><div><i className="dot-red"/><span>Bloqueadas</span><b>1</b></div></div>
          <div className="sprint-footer"><span><Icon name="calendar"/> 5 dias restantes</span><span>Dados ilustrativos</span></div>
        </ChartCard>
      </section>

      <section className="content-grid" id="projects">
        <div className="surface projects-panel">
          <div className="section-heading"><div><p className="eyebrow">ESTRUTURA DE TRABALHO</p><h2>Projetos</h2></div><a href="#governance" className="text-action">Gerenciar <Icon name="arrow-right"/></a></div>
          {projects.length ? <div className="community-grid">{projects.map((project, index) => {
            const projectAssignments = assignments.filter(item => item.project_id === project.id)
            const done = projectAssignments.filter(item => item.state === 'completed').length
            const progress = projectAssignments.length ? Math.round((done / projectAssignments.length) * 100) : 0
            const community = communities.find(item => item.id === project.community_id)
            return <article className="community-card" key={project.id}><div className={`community-symbol community-symbol-${index % 3}`}><Icon name="folder"/></div><div className="community-card-title"><b>{project.name}</b><small>{community?.name || 'Comunidade'} · {project.jira_project_key || 'Sem chave Jira'} · {project.team_ids.length} times</small></div><span className="community-percent">{progress}%</span><div className="progress-track community-progress"><i style={{ width: `${progress}%` }}/></div></article>
          })}</div> : <div className="empty-state"><span className="empty-icon"><Icon name="folder-open"/></span><b>Nenhum projeto visível</b><p>Crie um projeto em uma Comunidade para organizar issues, times e entregas.</p></div>}
        </div>
        <div className="surface integrations-mini">
          <div className="section-heading"><div><p className="eyebrow">CONECTORES</p><h2>Integrações</h2></div><a href="#integrations" className="text-action">Ver todas</a></div>
          {(['jira', 'github'] as const).map(provider => {
            const configured = connectedProviders.has(provider)
            const item = integrations.find(integration => integration.provider === provider)
            return <div className="connector-row" key={provider}><span className={`connector-logo ${provider}`}><Icon name={provider === 'jira' ? 'jira' : 'github'}/></span><span className="connector-info"><b>{provider === 'jira' ? 'Jira Software' : 'GitHub'}</b><small>{item?.display_name || 'Ainda não configurado'}</small></span><span className={configured ? 'connector-status status-demo' : 'connector-status'}><i/>{configured ? 'Fake ativo' : 'Não conectado'}</span></div>
          })}
          <div className="connector-warning"><Icon name="info"/><span>Os conectores desta versão são simulados. Não insira tokens reais.</span></div>
        </div>
      </section>

      <section className="surface tasks-panel" id="tasks">
        <div className="section-heading task-heading"><div><p className="eyebrow">EXECUÇÃO</p><h2>Meu trabalho</h2></div><div className="task-tools"><label className="table-search"><Icon name="search"/><input aria-label="Filtrar atribuições" placeholder="Buscar issue ou tarefa" value={search} onChange={event => setSearch(event.target.value)}/></label><span className="soft-pill neutral-pill">{filteredAssignments.length} itens</span></div></div>
        {filteredAssignments.length ? <div className="task-list">{filteredAssignments.slice(0, 8).map(item => <div className="task-row" key={item.id}><span className="task-check"><Icon name="check"/></span><div className="task-title"><b>{item.title}</b><small>{item.jira_issue_key} · Atualizada em {formatDate(item.updated_at)}</small></div><StatusPill state={item.state}/><span className="task-community">{communities.find(community => community.id === item.community_id)?.name || 'Comunidade'}</span><button className="row-menu" title="Abrir atribuição" onClick={() => setMessage(`Atribuição ${item.jira_issue_key}: detalhes completos estarão disponíveis na tela de atribuição.`)}><Icon name="more"/></button></div>)}</div> : <div className="empty-state task-empty"><span className="empty-icon"><Icon name="check-square"/></span><b>{search ? 'Nenhum resultado para esta busca' : 'Seu trabalho aparecerá aqui'}</b><p>{search ? 'Tente buscar por outra chave Jira ou título.' : 'Quando houver atribuições no seu escopo, elas serão listadas aqui.'}</p></div>}
      </section>

      <section className="analytics-section" id="analytics">
        <div className="section-heading analytics-heading"><div><p className="eyebrow">INTELIGÊNCIA DE ENTREGA</p><h2>Analytics e relatórios</h2><p className="section-subtitle">Gráficos inspirados nas análises do Development Analytics existente.</p></div><span className="soft-pill demo-pill"><Icon name="sparkles"/> Amostra de demonstração</span></div>
        <div className="analytics-grid">
          <ChartCard title="Entregas por desenvolvedor" subtitle="Tasks por pessoa e situação"><StackedBars rows={demoDevelopers} colors={taskColors}/></ChartCard>
          <ChartCard title="Esforço diário (worklogs)" subtitle="Horas registradas por dia"><LineChart series={demoWorklogs} labels={['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']} height={174}/></ChartCard>
          <ChartCard title="Commits por autor" subtitle="Entregues × em branch"><StackedBars rows={demoCommits} colors={commitColors}/></ChartCard>
          <ChartCard title="Média de horas por tag" subtitle="Horas médias nas tarefas concluídas"><HorizontalBars rows={[{ label: 'Backend', value: 6.8 }, { label: 'Frontend', value: 5.4 }, { label: 'UX / Design', value: 4.1 }, { label: 'Testes', value: 3.6 }, { label: 'Sem tag', value: 2.8 }]}/></ChartCard>
          <ChartCard title="Burnup da Sprint" subtitle="Pontos entregues versus escopo planejado"><LineChart series={[{ name: 'Entregues', color: '#36b57a', values: [2, 5, 8, 10, 14, 17, 21] }, { name: 'Escopo', color: '#b9a8e5', values: [22, 22, 24, 24, 26, 26, 26] }]} labels={['01 dez', '03 dez', '05 dez', '07 dez', '09 dez', '11 dez', '12 dez']} height={174}/></ChartCard>
          <ChartCard title="Tempo em status" subtitle="Tempo médio que as issues permanecem em cada etapa"><HorizontalBars rows={[{ label: 'A fazer', value: 1.4, color: '#9e9eaa' }, { label: 'Em andamento', value: 3.8, color: '#6b4bd3' }, { label: 'Em revisão', value: 1.7, color: '#e7ae57' }, { label: 'Concluída', value: 2.1, color: '#36b57a' }]} unit=" dias"/></ChartCard>
          <ChartCard title="Burndown da meta" subtitle="Trabalho restante ao longo da Sprint"><LineChart series={[{ name: 'Realizado', color: '#4b8bd7', values: [68, 60, 55, 47, 38, 25, 14] }, { name: 'Ideal', color: '#b7a7e8', values: [68, 57, 46, 35, 24, 13, 0] }]} labels={['01 dez', '03 dez', '05 dez', '07 dez', '09 dez', '11 dez', '12 dez']} height={174}/></ChartCard>
        </div>
      </section>

      <section className="bottom-grid" id="integrations">
        <div className="surface integration-panel">
          <div className="section-heading"><div><p className="eyebrow">JIRA + GITHUB</p><h2>Gerenciar integrações</h2></div><span className="soft-pill neutral-pill">{integrations.length} conexões</span></div>
          <div className="integration-list">{integrations.map(item => <div className="integration-item" key={item.id}><span className={`connector-logo ${item.provider}`}><Icon name={item.provider === 'jira' ? 'jira' : 'github'}/></span><div className="integration-item-main"><b>{item.display_name}</b><small>{item.provider.toUpperCase()} · {item.status} · {item.credential_configured ? 'Credencial armazenada' : 'Sem credencial'}</small></div><button className="secondary-button small-button" onClick={() => void sync(item.id)} disabled={item.provider !== 'jira'}>{item.provider === 'jira' ? 'Sincronizar fake' : 'Disponível para sugestões'}</button></div>)}
            {!integrations.length && <div className="empty-inline">Nenhuma integração adicionada. Crie um conector fake para testar a jornada.</div>}
          </div>
          <form className="integration-create" onSubmit={createIntegration}><div className="integration-create-fields"><label>Provedor<select value={integrationProvider} onChange={event => setIntegrationProvider(event.target.value as 'jira' | 'github')}><option value="jira">Jira</option><option value="github">GitHub</option></select></label><label>Nome da conexão<input required value={integrationName} onChange={event => setIntegrationName(event.target.value)}/></label></div><button className="primary-button" disabled={creating}><Icon name="plus"/>{creating ? 'Criando…' : 'Adicionar conexão de teste'}</button></form>
          <div className="security-note"><Icon name="shield-check"/><p><b>Ambiente seguro de demonstração</b><br/>Os adaptadores atuais são fake. Não cole chaves Jira/GitHub reais nesta tela: elas não ativarão chamadas externas nesta versão.</p></div>
        </div>
        <div className="surface governance-panel" id="governance">
          <div className="section-heading"><div><p className="eyebrow">ACESSO E CONTROLE</p><h2>Governança</h2></div><span className="governance-mark"><Icon name="shield-check"/></span></div>
          <p className="governance-copy">A operação respeita a Organização selecionada e os papéis atribuídos. Owner e Admin não recebem acesso automático a todo o conteúdo operacional.</p>
          <div className="governance-check"><Icon name="check-circle"/><span>Escopo por Organização</span><b>Ativo</b></div>
          <div className="governance-check"><Icon name="check-circle"/><span>Autorização por recurso</span><b>Ativo</b></div>
          <div className="governance-check"><Icon name="alert-circle"/><span>Upload de arquivos</span><b className="pending-label">Bloqueado</b></div>
          <div className="governance-check"><Icon name="alert-circle"/><span>Retenção configurada</span><b className="pending-label">Aguardando aprovação</b></div>
          <div className="governance-actions"><form className="community-form" onSubmit={createCommunity}><label>Nova Comunidade<input required value={communityName} onChange={event => setCommunityName(event.target.value)} placeholder="Ex.: Plataforma"/></label><button className="secondary-button" type="submit">Criar Comunidade</button></form></div>
        </div>
      </section>

      <footer className="app-footer"><span>Vulpes Work <b>·</b> Fase 1</span><span>Analytics demonstrativo · Integrações fake · Sem chamadas externas</span></footer>
    </main>
  </div>
}
