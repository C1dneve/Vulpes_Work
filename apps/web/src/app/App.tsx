import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { AuthLayout } from '../shared/components/AuthLayout'
import { BootstrapPage } from '../features/bootstrap/pages/BootstrapPage'
import { DashboardPage } from '../features/dashboard/pages/DashboardPage'
import { LoginPage } from '../features/auth/pages/LoginPage'
import { acceptInvitationForToken, bootstrapStatus, loadSession, organizationsForToken, saveSession, type OrganizationSummary, type Session } from '../shared/api/api'

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession())
  const [bootstrapCompleted, setBootstrapCompleted] = useState<boolean | null>(null)
  const [bootstrapStatusError, setBootstrapStatusError] = useState('')
  const [pendingToken, setPendingToken] = useState<string | null>(null)
  const [organizations, setOrganizations] = useState<OrganizationSummary[]>([])
  const [identity, setIdentity] = useState<{ email: string; full_name: string } | null>(null)
  const [selectedOrganization, setSelectedOrganization] = useState('')
  const [invitationOrganization, setInvitationOrganization] = useState('')
  const [invitationToken, setInvitationToken] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const refreshBootstrapStatus = useCallback(async () => {
    setBootstrapStatusError('')
    try {
      const result = await bootstrapStatus()
      setBootstrapCompleted(result.completed)
    } catch (err) {
      setBootstrapCompleted(null)
      setBootstrapStatusError(err instanceof Error ? err.message : 'Não foi possível verificar o estado da instalação.')
    }
  }, [])

  useEffect(() => {
    if (!session) void refreshBootstrapStatus()
  }, [session, refreshBootstrapStatus])

  const activate = useCallback((token: string, organizationId: string, email: string) => {
    const next = { access_token: token, organization_id: organizationId, user_email: email }
    saveSession(next)
    setSession(next)
  }, [])

  useEffect(() => {
    const fragment = new URLSearchParams(window.location.hash.replace(/^#/, ''))
    const token = fragment.get('access_token')
    if (!token) return
    window.history.replaceState({}, document.title, `${window.location.pathname}${window.location.search}`)
    setPendingToken(token)
    setLoading(true)
    void organizationsForToken(token).then(result => {
      setIdentity(result.user)
      setOrganizations(result.organizations)
      setSelectedOrganization(result.organizations[0]?.id || '')
      if (result.organizations.length === 1) activate(token, result.organizations[0].id, result.user.email)
    }).catch(err => setError(err instanceof Error ? err.message : 'Falha ao localizar Organizações'))
      .finally(() => setLoading(false))
  }, [activate])

  function setReady(next: Session | null) { setSession(next); saveSession(next) }

  async function acceptInvitation(event: FormEvent) {
    event.preventDefault()
    if (!pendingToken || !identity) return
    setError(''); setLoading(true)
    try {
      await acceptInvitationForToken(pendingToken, invitationOrganization.trim(), invitationToken.trim())
      const result = await organizationsForToken(pendingToken)
      setOrganizations(result.organizations)
      setSelectedOrganization(result.organizations[0]?.id || '')
      if (result.organizations.length === 1) activate(pendingToken, result.organizations[0].id, result.user.email)
      setInvitationToken('')
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível aceitar o convite') }
    finally { setLoading(false) }
  }

  if (session) return <DashboardPage session={session} onLogout={() => setReady(null)} />

  if (pendingToken) {
    return <AuthLayout>
      <div className="auth-selection-content">
        <p className="auth-kicker">ACESSO À ORGANIZAÇÃO</p>
        <h1>Escolha sua <span>Organização</span></h1>
        {identity && <p className="auth-description">Sessão de {identity.full_name} · {identity.email}</p>}
        {loading && <p className="auth-provider-hint">Consultando seus acessos…</p>}
        {error && <div className="auth-inline-warning" role="alert">{error}</div>}
        {organizations.length > 1 && <form className="bootstrap-form" onSubmit={event => { event.preventDefault(); if (identity && selectedOrganization) activate(pendingToken, selectedOrganization, identity.email) }}>
          <label>Organização<select required value={selectedOrganization} onChange={event => setSelectedOrganization(event.target.value)}>
            {organizations.map(org => <option key={org.id} value={org.id}>{org.name} ({org.slug})</option>)}
          </select></label>
          <button className="auth-primary-button" disabled={!selectedOrganization}>Continuar <span>→</span></button>
        </form>}
        {organizations.length === 0 && !loading && <>
          <p className="auth-provider-hint">Nenhuma Organização ativa está vinculada a esta conta. Use o ID da Organização e o token recebido no convite.</p>
          <form className="bootstrap-form" onSubmit={acceptInvitation}>
            <label>ID da Organização<input required value={invitationOrganization} onChange={e => setInvitationOrganization(e.target.value)} /></label>
            <label>Token do convite<input required type="password" value={invitationToken} onChange={e => setInvitationToken(e.target.value)} autoComplete="off" /></label>
            <button className="auth-primary-button" disabled={loading}>Aceitar convite <span>→</span></button>
          </form>
        </>}
        <button className="auth-text-button" onClick={() => { setPendingToken(null); setOrganizations([]); setIdentity(null); setError('') }}>Voltar ao login</button>
      </div>
    </AuthLayout>
  }

  if (bootstrapCompleted === null) {
    return <AuthLayout>
      <div className="auth-selection-content">
        <p className="auth-kicker">VULPES WORK</p>
        <h1>Verificando sua <span>instalação</span></h1>
        <p className="auth-description">Estamos verificando se esta instalação já possui uma Organização configurada.</p>
        {bootstrapStatusError && <div className="auth-inline-warning" role="alert">{bootstrapStatusError}</div>}
        <button className="auth-primary-button" onClick={() => void refreshBootstrapStatus()}>Tentar novamente <span>↻</span></button>
      </div>
    </AuthLayout>
  }

  if (bootstrapCompleted) {
    return <LoginPage />
  }

  return <BootstrapPage onReady={next => { setBootstrapCompleted(true); setReady(next) }} />
}
