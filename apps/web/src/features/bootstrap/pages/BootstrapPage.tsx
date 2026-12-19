import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api } from '../../../shared/api/api'

type Props = { onCreated: (email: string, emailDeliveryConfigured: boolean) => void }

export function BootstrapPage({ onCreated }: Props) {
  const [values, setValues] = useState({
    token: '', organization_name: '', organization_slug: '', email: '', full_name: '', password: '', confirm_password: '',
  })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const update = (key: keyof typeof values, value: string) => setValues(current => ({ ...current, [key]: value }))

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    if (values.password !== values.confirm_password) {
      setError('As senhas não coincidem.'); setBusy(false); return
    }
    try {
      const result = await api<{ user: { email: string }; email_delivery_configured: boolean }>(
        '/auth/bootstrap/owner', null, {
          method: 'POST', body: JSON.stringify({
            token: values.token, organization_name: values.organization_name,
            organization_slug: values.organization_slug, email: values.email,
            full_name: values.full_name, password: values.password,
          }),
        },
      )
      onCreated(result.user.email, result.email_delivery_configured)
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível inicializar a Organização') }
    finally { setBusy(false) }
  }

  return <AuthLayout>
    <div className="bootstrap-content">
      <p className="auth-kicker">PRIMEIRA CONFIGURAÇÃO</p>
      <h1>Inicie sua <span>Organização</span></h1>
      <p className="auth-description">Crie a Organização e a conta do primeiro Owner. O acesso normal será liberado depois da verificação do e-mail.</p>
      <form onSubmit={submit} className="auth-form">
        <label>Token operacional<input required minLength={24} maxLength={500} type="password" value={values.token} onChange={e => update('token', e.target.value)} autoComplete="off" /></label>
        <label>Nome da Organização<input required maxLength={500} value={values.organization_name} onChange={e => update('organization_name', e.target.value)} /></label>
        <label>Identificador (slug)<input required minLength={2} maxLength={80} pattern="[a-z0-9]+(?:-[a-z0-9]+)*" value={values.organization_slug} onChange={e => update('organization_slug', e.target.value)} /></label>
        <div className="bootstrap-form-row">
          <label>Nome do Owner<input required maxLength={160} value={values.full_name} onChange={e => update('full_name', e.target.value)} /></label>
          <label>E-mail<input required type="email" maxLength={320} autoComplete="email" value={values.email} onChange={e => update('email', e.target.value)} /></label>
        </div>
        <label>Senha (mínimo de 12 caracteres)<input required minLength={12} maxLength={128} type="password" autoComplete="new-password" value={values.password} onChange={e => update('password', e.target.value)} /></label>
        <label>Confirmar senha<input required minLength={12} maxLength={128} type="password" autoComplete="new-password" value={values.confirm_password} onChange={e => update('confirm_password', e.target.value)} /></label>
        {error && <p className="auth-form-error" role="alert">{error}</p>}
        <button className="auth-primary-button" disabled={busy}>{busy ? 'Inicializando…' : 'Criar Organização e Owner'} <span>→</span></button>
      </form>
      <p className="auth-provider-hint">O bootstrap é exclusivo da primeira configuração e só pode ser consumido uma vez.</p>
    </div>
  </AuthLayout>
}
