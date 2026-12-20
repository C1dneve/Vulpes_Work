import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api, type AuthSession, type Session } from '../../../shared/api/api'

type Props = { auth: AuthSession; onLogout: () => void }

export function AccountSecurityPage({ auth, onLogout }: Props) {
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const session: Session = {
    user_id: auth.user.id, user_email: auth.user.email, user_full_name: auth.user.full_name,
    email_verified: auth.user.email_verified, organization_id: null,
  }
  async function startLink(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(''); setMessage('')
    try {
      const result = await api<{ authorization_url: string }>('/auth/oidc/link/start', session, {
        method: 'POST', headers: { Accept: 'application/json' }, body: JSON.stringify({ password }),
      })
      window.location.assign(result.authorization_url)
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível iniciar a associação Google') }
    finally { setBusy(false) }
  }
  const googleStatus = new URLSearchParams(window.location.search).get('google')
  return <AuthLayout><div className="login-content">
    <p className="auth-kicker">SEGURANÇA DA CONTA</p>
    <h1>Suas <span>identidades</span></h1>
    <p className="auth-description">{auth.user.full_name} · {auth.user.email}</p>
    {!auth.user.email_verified && <div className="auth-inline-warning">Seu e-mail ainda não está verificado.</div>}
    {googleStatus === 'linked' && <p className="auth-success-text" role="status">Conta Google associada com sucesso.</p>}
    {googleStatus === 'failed' && <div className="auth-inline-warning" role="alert">A associação Google não foi concluída. Verifique sua sessão e tente novamente.</div>}
    <div className="auth-method-card">
      <b>Senha local</b><span>{auth.auth_methods.local_password ? 'Configurada' : 'Não configurada'}</span>
      <small>A senha local é necessária para confirmar a associação de uma conta Google existente.</small>
    </div>
    <div className="auth-method-card">
      <b>Google</b><span>{auth.auth_methods.google_linked ? 'Associado' : 'Não associado'}</span>
      <small>Uma identidade Google só pode pertencer a uma conta Vulpeswork.</small>
    </div>
    {!auth.auth_methods.google_linked && auth.auth_methods.local_password && <form className="auth-form" onSubmit={startLink}>
      <h2>Associar Google</h2>
      <label>Confirme sua senha local<input required minLength={12} maxLength={128} type="password" autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} /></label>
      {error && <p className="auth-form-error" role="alert">{error}</p>}
      <button className="auth-primary-button" disabled={busy}>{busy ? 'Preparando…' : 'Continuar com Google'} <span>→</span></button>
    </form>}
    {!auth.auth_methods.local_password && !auth.auth_methods.google_linked && <p className="auth-provider-hint">Esta conta não tem senha local para a reautenticação exigida. A associação de outro provedor não está disponível nesta etapa.</p>}
    {message && <p className="auth-success-text" role="status">{message}</p>}
    <a className="auth-secondary-link" href="/">Voltar ao Vulpes Work</a>
    <button className="auth-text-button" onClick={onLogout}>Sair da conta</button>
  </div></AuthLayout>
}
