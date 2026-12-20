import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api } from '../../../shared/api/api'

export function RegisterPage() {
  const [values, setValues] = useState({ full_name: '', email: '', password: '', confirm_password: '' })
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [deliveryConfigured, setDeliveryConfigured] = useState<boolean | null>(null)
  const [error, setError] = useState('')
  const update = (key: keyof typeof values, value: string) => setValues(current => ({ ...current, [key]: value }))

  async function submit(event: FormEvent) {
    event.preventDefault(); setError('')
    if (values.password !== values.confirm_password) { setError('As senhas não coincidem.'); return }
    setBusy(true)
    try {
      const result = await api<{ email_delivery_configured: boolean }>('/auth/register', null, {
        method: 'POST', body: JSON.stringify({ full_name: values.full_name, email: values.email, password: values.password }),
      })
      setDeliveryConfigured(result.email_delivery_configured)
      setSent(true)
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível concluir o cadastro') }
    finally { setBusy(false) }
  }

  return <AuthLayout><div className="login-content">
    <p className="auth-kicker">NOVA CONTA</p>
    <h1>Crie sua <span>identidade</span></h1>
    {!sent ? <>
      <p className="auth-description">Cadastre sua conta global. Você precisará verificar o e-mail antes de entrar.</p>
      <form className="auth-form" onSubmit={submit}>
        <label>Nome completo<input required minLength={1} maxLength={160} autoComplete="name" value={values.full_name} onChange={event => update('full_name', event.target.value)} /></label>
        <label>E-mail<input required type="email" maxLength={320} autoComplete="email" value={values.email} onChange={event => update('email', event.target.value)} /></label>
        <label>Senha (12 a 128 caracteres)<input required type="password" minLength={12} maxLength={128} autoComplete="new-password" value={values.password} onChange={event => update('password', event.target.value)} /></label>
        <label>Confirmar senha<input required type="password" minLength={12} maxLength={128} autoComplete="new-password" value={values.confirm_password} onChange={event => update('confirm_password', event.target.value)} /></label>
        {error && <p className="auth-form-error" role="alert">{error}</p>}
        <button className="auth-primary-button" disabled={busy}>{busy ? 'Enviando…' : 'Criar conta'} <span>→</span></button>
      </form>
    </> : <div className="auth-success-panel" role="status">
      <h2>Solicitação recebida</h2>
      <p>Se o cadastro puder ser concluído, enviaremos um link de verificação para o endereço informado. Confira também sua caixa de spam.</p>
      {deliveryConfigured === false && <p className="auth-inline-warning">O envio de e-mail ainda não está habilitado neste ambiente. Peça ao operador para configurar SMTP/Mailpit e depois solicite o reenvio da verificação.</p>}
      <a className="auth-primary-button auth-button-link" href={`/verify-email?email=${encodeURIComponent(values.email)}`}>Abrir verificação / reenviar <span>→</span></a>
    </div>}
    <a className="auth-secondary-link" href="/login">Voltar para entrar</a>
  </div></AuthLayout>
}
