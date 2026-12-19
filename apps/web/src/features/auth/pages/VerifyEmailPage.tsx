import { useEffect, useRef, useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api } from '../../../shared/api/api'

export function VerifyEmailPage({ token }: { token: string | null }) {
  const [status, setStatus] = useState<'checking' | 'verified' | 'invalid' | 'idle'>('checking')
  const verificationStarted = useRef(false)
  const [deliveryUnavailable, setDeliveryUnavailable] = useState(
    new URLSearchParams(window.location.search).get('delivery') === 'disabled',
  )
  const [email, setEmail] = useState(() => new URLSearchParams(window.location.search).get('email') || '')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!token) { setStatus('idle'); return }
    // React StrictMode replays effects in development. A one-time verification
    // token must be submitted only once even during that replay.
    if (verificationStarted.current) return
    verificationStarted.current = true
    void api<{ status: string }>('/auth/email/verify', null, {
      method: 'POST', body: JSON.stringify({ token }),
    }).then(() => setStatus('verified'))
      .catch(err => { setStatus('invalid'); setError(err instanceof Error ? err.message : 'Link inválido ou expirado') })
  }, [token])

  async function resend(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(''); setMessage('')
    try {
      const result = await api<{ message: string; email_delivery_configured: boolean }>('/auth/email/resend', null, {
        method: 'POST', body: JSON.stringify({ email }),
      })
      setDeliveryUnavailable(!result.email_delivery_configured)
      setMessage(result.message || 'Se a solicitação puder ser concluída, enviaremos um novo link.')
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível solicitar o reenvio') }
    finally { setBusy(false) }
  }

  return <AuthLayout><div className="login-content">
    <p className="auth-kicker">VERIFICAÇÃO DE E-MAIL</p>
    <h1>Confirme seu <span>e-mail</span></h1>
    {status === 'checking' && <p className="auth-description">Validando o link de uso único…</p>}
    {status === 'verified' && <div className="auth-success-panel" role="status">
      <h2>E-mail verificado</h2><p>Sua conta está pronta para entrar. A verificação foi concluída e o link não poderá ser reutilizado.</p>
      <a className="auth-primary-button auth-button-link" href="/login">Ir para o login <span>→</span></a>
    </div>}
    {(status === 'idle' || status === 'invalid') && <>
      {deliveryUnavailable && <div className="auth-inline-warning" role="status">O envio de e-mail está desabilitado neste ambiente. Configure SMTP/Mailpit e solicite o reenvio abaixo.</div>}
      <p className="auth-description">{status === 'invalid'
        ? 'O link pode ter expirado ou já ter sido utilizado.'
        : email ? 'Conta criada. Confira sua caixa de entrada e use o link enviado. Se não recebeu, solicite outro abaixo.'
          : 'Informe o e-mail da sua conta para solicitar um link de verificação.'}</p>
      {status === 'invalid' && error && <div className="auth-inline-warning" role="alert">{error}</div>}
      <form className="auth-form" onSubmit={resend}>
        <label>E-mail<input required type="email" maxLength={320} autoComplete="email" value={email} onChange={event => setEmail(event.target.value)} /></label>
        {message && <p className="auth-success-text" role="status">{message}</p>}
        {status === 'idle' && error && <p className="auth-form-error" role="alert">{error}</p>}
        <button className="auth-primary-button" disabled={busy}>{busy ? 'Solicitando…' : 'Reenviar verificação'} <span>→</span></button>
      </form>
    </>}
    <a className="auth-secondary-link" href="/login">Voltar para entrar</a>
  </div></AuthLayout>
}
