import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api } from '../../../shared/api/api'

export function ResetPasswordPage({ token }: { token: string | null }) {
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent) {
    event.preventDefault(); setError('')
    if (!token) { setError('O link de redefinição não contém um token válido. Solicite outro.'); return }
    if (password !== confirmation) { setError('As senhas não coincidem.'); return }
    setBusy(true)
    try {
      await api('/auth/password/reset', null, { method: 'POST', body: JSON.stringify({ token, new_password: password }) })
      setDone(true)
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível redefinir a senha') }
    finally { setBusy(false) }
  }
  return <AuthLayout><div className="login-content">
    <p className="auth-kicker">NOVA SENHA</p>
    <h1>Proteja sua <span>conta</span></h1>
    {done ? <div className="auth-success-panel" role="status">
      <h2>Senha redefinida</h2><p>As sessões anteriores foram revogadas. Entre novamente com sua nova senha.</p>
      <a className="auth-primary-button auth-button-link" href="/login">Ir para o login <span>→</span></a>
    </div> : <>
      <p className="auth-description">Escolha uma senha entre 12 e 128 caracteres. O link é válido por 30 minutos e só pode ser usado uma vez.</p>
      <form className="auth-form" onSubmit={submit}>
        <label>Nova senha<input required minLength={12} maxLength={128} type="password" autoComplete="new-password" value={password} onChange={event => setPassword(event.target.value)} /></label>
        <label>Confirmar nova senha<input required minLength={12} maxLength={128} type="password" autoComplete="new-password" value={confirmation} onChange={event => setConfirmation(event.target.value)} /></label>
        {error && <p className="auth-form-error" role="alert">{error}</p>}
        <button className="auth-primary-button" disabled={busy || !token}>{busy ? 'Salvando…' : 'Redefinir senha'} <span>→</span></button>
      </form>
      {!token && <a className="auth-secondary-link" href="/forgot-password">Solicitar novo link</a>}
    </>}
  </div></AuthLayout>
}
