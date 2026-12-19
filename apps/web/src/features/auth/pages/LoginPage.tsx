import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { Icon } from '../../../shared/components/Icon'
import { api } from '../../../shared/api/api'

type Props = { statusMessage?: string }

function GoogleMark() {
  return <span className="google-mark" aria-hidden="true">G</span>
}

export function LoginPage({ statusMessage }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [showHelp, setShowHelp] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      await api('/auth/login', null, { method: 'POST', body: JSON.stringify({ email, password }) })
      window.location.replace('/')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível entrar')
    } finally { setBusy(false) }
  }

  return <AuthLayout>
    <div className="login-content">
      <p className="auth-kicker">BEM-VINDO DE VOLTA</p>
      <h1>Entre no seu <span>workspace</span></h1>
      <p className="auth-description">Acesse sua Organização e continue acompanhando entregas, revisões e evolução da equipe.</p>
      {statusMessage && <div className="auth-inline-warning" role="status"><Icon name="info" />{statusMessage}</div>}
      {error && <div className="auth-inline-warning" role="alert"><Icon name="alert-circle" />{error}</div>}
      <form className="auth-form" onSubmit={submit}>
        <label>E-mail<input type="email" required maxLength={320} autoComplete="username" value={email} onChange={event => setEmail(event.target.value)} /></label>
        <label>Senha<input type="password" required maxLength={128} autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} /></label>
        <div className="auth-form-inline"><a href="/forgot-password">Esqueci minha senha</a></div>
        <button className="auth-primary-button" disabled={busy}>{busy ? 'Entrando…' : 'Entrar com e-mail'} <span>→</span></button>
      </form>
      <div className="auth-access-label"><span /> OU <span /></div>
      <a className="auth-provider-button auth-google-button" href="/api/v1/auth/oidc/login">
        <GoogleMark /><span>Continuar com Google</span><Icon name="arrow-right" />
      </a>
      <p className="auth-provider-hint">Ainda não tem uma conta? <a href="/register">Criar conta</a></p>
      <button className="auth-help-button" type="button" onClick={() => setShowHelp(value => !value)} aria-expanded={showHelp}>
        <Icon name="help-circle" size={18} /> Precisa de ajuda?
      </button>
      {showHelp && <div className="auth-help-panel">
        <b>Não consegue entrar?</b>
        <p>Confirme o endereço de e-mail e a senha cadastrados. Se não verificou seu e-mail, use o link de verificação recebido ou solicite um novo.</p>
      </div>}
    </div>
  </AuthLayout>
}
