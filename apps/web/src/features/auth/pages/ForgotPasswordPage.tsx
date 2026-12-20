import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api } from '../../../shared/api/api'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [deliveryConfigured, setDeliveryConfigured] = useState<boolean | null>(null)
  const [error, setError] = useState('')
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const result = await api<{ email_delivery_configured: boolean }>('/auth/password/forgot', null, { method: 'POST', body: JSON.stringify({ email }) })
      setDeliveryConfigured(result.email_delivery_configured)
      setSent(true)
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível processar a solicitação') }
    finally { setBusy(false) }
  }
  return <AuthLayout><div className="login-content">
    <p className="auth-kicker">RECUPERAÇÃO DE CONTA</p>
    <h1>Redefina sua <span>senha</span></h1>
    {!sent ? <>
      <p className="auth-description">Informe o e-mail cadastrado. Se houver uma conta elegível, enviaremos um link de redefinição.</p>
      <form className="auth-form" onSubmit={submit}>
        <label>E-mail<input required type="email" maxLength={320} autoComplete="email" value={email} onChange={event => setEmail(event.target.value)} /></label>
        {error && <p className="auth-form-error" role="alert">{error}</p>}
        <button className="auth-primary-button" disabled={busy}>{busy ? 'Enviando…' : 'Enviar instruções'} <span>→</span></button>
      </form>
    </> : <div className="auth-success-panel" role="status">
      <h2>Solicitação recebida</h2><p>Se o endereço puder ser recuperado, enviaremos instruções. O link de redefinição expira em 30 minutos.</p>
      {deliveryConfigured === false && <p className="auth-inline-warning">O envio de e-mail está desabilitado neste ambiente. Configure SMTP/Mailpit antes de solicitar um novo link.</p>}
      <a className="auth-primary-button auth-button-link" href="/login">Voltar para entrar <span>→</span></a>
    </div>}
    <a className="auth-secondary-link" href="/login">Voltar para entrar</a>
  </div></AuthLayout>
}
