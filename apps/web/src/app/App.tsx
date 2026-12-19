import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { AuthLayout } from '../shared/components/AuthLayout'
import { BootstrapPage } from '../features/bootstrap/pages/BootstrapPage'
import { DashboardPage } from '../features/dashboard/pages/DashboardPage'
import { LoginPage } from '../features/auth/pages/LoginPage'
import { RegisterPage } from '../features/auth/pages/RegisterPage'
import { VerifyEmailPage } from '../features/auth/pages/VerifyEmailPage'
import { ForgotPasswordPage } from '../features/auth/pages/ForgotPasswordPage'
import { ResetPasswordPage } from '../features/auth/pages/ResetPasswordPage'
import { AccountSecurityPage } from '../features/auth/pages/AccountSecurityPage'
import {
  acceptInvitation as acceptInvitationForOrg, bootstrapStatus, clearCsrfToken, getCsrfToken,
  loadCurrentSession, logout, organizationsForCurrentSession, SESSION_EXPIRED_EVENT,
  type AuthSession, type OrganizationSummary, type Session,
} from '../shared/api/api'

type Props = { initialSensitiveToken: string | null }

function appSession(auth: AuthSession, organizationId: string | null): Session {
  return {
    user_id: auth.user.id,
    user_email: auth.user.email,
    user_full_name: auth.user.full_name,
    email_verified: auth.user.email_verified,
    organization_id: organizationId,
  }
}

function LoadingScreen({ message, error, onRetry }: { message: string; error?: string; onRetry?: () => void }) {
  return <AuthLayout><div className="auth-selection-content">
    <p className="auth-kicker">VULPES WORK</p>
    <h1>{message}</h1>
    {error && <div className="auth-inline-warning" role="alert">{error}</div>}
    {onRetry && <button className="auth-primary-button" onClick={onRetry}>Tentar novamente <span>↻</span></button>}
  </div></AuthLayout>
}

function OrganizationChooser({
  organizations, onChoose, onLogout,
}: { organizations: OrganizationSummary[]; onChoose: (organizationId: string) => void; onLogout: () => void }) {
  const [selected, setSelected] = useState(organizations[0]?.id || '')
  return <AuthLayout><div className="auth-selection-content">
    <p className="auth-kicker">ACESSO À ORGANIZAÇÃO</p>
    <h1>Escolha sua <span>Organização</span></h1>
    <p className="auth-description">Sua conta tem acesso a mais de uma Organização. Escolha onde deseja trabalhar.</p>
    <form className="auth-form" onSubmit={event => { event.preventDefault(); if (selected) onChoose(selected) }}>
      <label>Organização<select required value={selected} onChange={event => setSelected(event.target.value)}>
        {organizations.map(org => <option key={org.id} value={org.id}>{org.name} ({org.slug})</option>)}
      </select></label>
      <button className="auth-primary-button" disabled={!selected}>Continuar <span>→</span></button>
    </form>
    <button className="auth-text-button" onClick={onLogout}>Sair da conta</button>
  </div></AuthLayout>
}

function NoOrganizationAccess({
  auth, onAccept, onLogout,
}: { auth: AuthSession; onAccept: (organizationId: string, token: string) => Promise<void>; onLogout: () => void }) {
  const [organizationId, setOrganizationId] = useState('')
  const [token, setToken] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try { await onAccept(organizationId.trim(), token.trim()) }
    catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível aceitar o convite') }
    finally { setBusy(false) }
  }
  return <AuthLayout><div className="auth-selection-content">
    <p className="auth-kicker">CONTA GLOBAL</p>
    <h1>Seu acesso está <span>pronto</span></h1>
    <p className="auth-description">{auth.user.email} ainda não possui uma Organização ativa vinculada. Para entrar, informe os dados do convite recebido.</p>
    <form className="auth-form" onSubmit={submit}>
      <label>ID da Organização<input required value={organizationId} onChange={event => setOrganizationId(event.target.value)} autoComplete="off" /></label>
      <label>Token do convite<input required type="password" value={token} onChange={event => setToken(event.target.value)} autoComplete="off" /></label>
      {error && <p className="auth-form-error" role="alert">{error}</p>}
      <button className="auth-primary-button" disabled={busy}>{busy ? 'Validando convite…' : 'Aceitar convite'} <span>→</span></button>
    </form>
    <a className="auth-secondary-link" href="/account/security">Configurações da conta</a>
    <button className="auth-text-button" onClick={onLogout}>Sair da conta</button>
  </div></AuthLayout>
}

export default function App({ initialSensitiveToken }: Props) {
  const pathname = window.location.pathname.replace(/\/+$/, '') || '/'
  const [loading, setLoading] = useState(true)
  const [bootstrapCompleted, setBootstrapCompleted] = useState<boolean | null>(null)
  const [auth, setAuth] = useState<AuthSession | null>(null)
  const [organizations, setOrganizations] = useState<OrganizationSummary[]>([])
  const [activeSession, setActiveSession] = useState<Session | null>(null)
  const [error, setError] = useState('')
  const oidcMessage = useMemo(() => {
    const code = new URLSearchParams(window.location.search).get('oidc')
    if (code === 'success') return 'Login Google concluído.'
    if (code === 'use_local_login') return 'Esta conta já possui acesso local. Entre com sua senha e associe o Google nas configurações da conta.'
    if (code === 'failed') return 'Não foi possível concluir o acesso Google. Tente novamente.'
    return undefined
  }, [])

  async function initialize() {
    setLoading(true); setError('')
    try {
      const current = await loadCurrentSession()
      setAuth(current)
      if (current) {
        await getCsrfToken()
        const access = await organizationsForCurrentSession(appSession(current, null))
        setOrganizations(access.organizations)
        if (access.organizations.length === 1) setActiveSession(appSession(current, access.organizations[0].id))
      } else {
        setActiveSession(null)
        setOrganizations([])
        const state = await bootstrapStatus()
        setBootstrapCompleted(state.completed)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível inicializar a aplicação')
    } finally { setLoading(false) }
  }

  useEffect(() => { void initialize() }, [])

  useEffect(() => {
    const onSessionExpired = () => {
      clearCsrfToken()
      setAuth(null); setActiveSession(null); setOrganizations([])
      const publicRoutes = ['/login', '/register', '/verify-email', '/forgot-password', '/reset-password']
      if (!publicRoutes.includes(pathname)) window.location.assign('/login?reason=session-expired')
    }
    window.addEventListener(SESSION_EXPIRED_EVENT, onSessionExpired)
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onSessionExpired)
  }, [pathname])

  async function chooseOrganization(organizationId: string) {
    if (!auth) return
    setActiveSession(appSession(auth, organizationId))
    if (window.location.pathname !== '/') window.history.replaceState({}, document.title, '/')
  }

  async function submitInvitation(organizationId: string, token: string) {
    if (!auth) throw new Error('Sessão não encontrada')
    const session = appSession(auth, organizationId)
    await acceptInvitationForOrg(session, organizationId, token)
    const access = await organizationsForCurrentSession(appSession(auth, null))
    setOrganizations(access.organizations)
    const selected = access.organizations.find(item => item.id === organizationId) || access.organizations[0]
    if (!selected) throw new Error('O convite foi processado, mas nenhuma Organização ativa foi encontrada')
    setActiveSession(appSession(auth, selected.id))
  }

  async function signOut() {
    if (auth) {
      try { await logout(appSession(auth, activeSession?.organization_id || null)) } catch { /* Server may already have expired the session. */ }
    }
    setAuth(null); setActiveSession(null); setOrganizations([])
    window.location.assign('/login')
  }

  // Public authentication routes. Sensitive query tokens have already been removed
  // from the address bar by main.tsx before React mounts.
  if (pathname === '/register') return <RegisterPage />
  if (pathname === '/verify-email') return <VerifyEmailPage token={initialSensitiveToken} />
  if (pathname === '/forgot-password') return <ForgotPasswordPage />
  if (pathname === '/reset-password') return <ResetPasswordPage token={initialSensitiveToken} />
  if (pathname === '/account/security') {
    if (loading) return <LoadingScreen message="Carregando sua conta…" error={error} onRetry={() => void initialize()} />
    if (!auth) return <LoginPage statusMessage="Entre para acessar as configurações de segurança da conta." />
    return <AccountSecurityPage auth={auth} onLogout={() => void signOut()} />
  }

  if (loading) return <LoadingScreen message="Preparando seu acesso…" error={error} onRetry={() => void initialize()} />

  if (auth && activeSession) return <DashboardPage session={activeSession} onLogout={() => void signOut()} />
  if (auth && organizations.length > 1) {
    return <OrganizationChooser organizations={organizations} onChoose={id => void chooseOrganization(id)} onLogout={() => void signOut()} />
  }
  if (auth) return <NoOrganizationAccess auth={auth} onAccept={submitInvitation} onLogout={() => void signOut()} />
  if (bootstrapCompleted === null) {
    return <LoadingScreen message="Verificando a instalação…" error={error || 'Não foi possível consultar o estado do bootstrap.'} onRetry={() => void initialize()} />
  }
  if (!bootstrapCompleted) return <BootstrapPage onCreated={(email, deliveryConfigured) => {
    const delivery = deliveryConfigured ? 'configured' : 'disabled'
    window.location.assign(`/verify-email?email=${encodeURIComponent(email)}&delivery=${delivery}`)
  }} />
  const sessionExpiredMessage = new URLSearchParams(window.location.search).get('reason') === 'session-expired'
    ? 'Sua sessão expirou. Entre novamente para continuar.' : undefined
  return <LoginPage statusMessage={oidcMessage || sessionExpiredMessage} />
}
