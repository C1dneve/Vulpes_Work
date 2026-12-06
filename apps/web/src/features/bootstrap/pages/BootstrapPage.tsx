import { useState, type FormEvent } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { api, type Session } from '../../../shared/api/api'

type Props = { onReady: (session: Session) => void }

export function BootstrapPage({ onReady }: Props) {
  const [values, setValues] = useState({ token: '', organization_name: '', organization_slug: '', email: '', full_name: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const update = (key: keyof typeof values, value: string) => setValues(current => ({ ...current, [key]: value }))

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const response = await api<{ access_token: string; organization: { id: string }; user: { email: string } }>(
        '/auth/bootstrap/owner', null, { method: 'POST', body: JSON.stringify(values) },
      )
      onReady({ access_token: response.access_token, organization_id: response.organization.id, user_email: response.user.email })
    } catch (err) { setError(err instanceof Error ? err.message : 'Não foi possível inicializar a Organização') }
    finally { setBusy(false) }
  }

  return <AuthLayout>
    <div className="bootstrap-content">
      <p className="auth-kicker">PRIMEIRA CONFIGURAÇÃO</p>
      <h1>Inicie sua <span>Organização</span></h1>
      <p className="auth-description">Crie a Organização e o primeiro Owner. Esta etapa é executada uma única vez por instalação.</p>
      <form onSubmit={submit} className="bootstrap-form">
        <label>Token operacional<input required minLength={24} type="password" value={values.token} onChange={e => update('token', e.target.value)} autoComplete="off" /></label>
        <label>Nome da Organização<input required value={values.organization_name} onChange={e => update('organization_name', e.target.value)} /></label>
        <label>Identificador (slug)<input required pattern="[a-z0-9]+(?:-[a-z0-9]+)*" value={values.organization_slug} onChange={e => update('organization_slug', e.target.value)} /></label>
        <div className="bootstrap-form-row">
          <label>Nome do Owner<input required value={values.full_name} onChange={e => update('full_name', e.target.value)} /></label>
          <label>E-mail<input required type="email" value={values.email} onChange={e => update('email', e.target.value)} /></label>
        </div>
        {error && <p className="auth-form-error" role="alert">{error}</p>}
        <button className="auth-primary-button" disabled={busy}>{busy ? 'Inicializando…' : 'Criar Organização e Owner'}<span aria-hidden="true">→</span></button>
      </form>
      <p className="auth-provider-hint">O bootstrap é exclusivo da primeira configuração. Depois dele, os acessos acontecem pelo provedor de identidade.</p>
      <a className="auth-secondary-link" href="/api/v1/auth/oidc/login">Já tenho acesso · Entrar com Google</a>
    </div>
  </AuthLayout>
}
