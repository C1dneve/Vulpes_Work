import { useState } from 'react'
import { AuthLayout } from '../../../shared/components/AuthLayout'
import { Icon } from '../../../shared/components/Icon'

type Props = { statusMessage?: string }

function GoogleMark() {
  return <span className="google-mark" aria-hidden="true">G</span>
}

export function LoginPage({ statusMessage }: Props) {
  const [showHelp, setShowHelp] = useState(false)
  return (
    <AuthLayout>
      <div className="login-content">
        <p className="auth-kicker">BEM-VINDO DE VOLTA</p>
        <h1>Entre no seu <span>workspace</span></h1>
        <p className="auth-description">Acesse sua Organização e continue acompanhando entregas, revisões e evolução da equipe.</p>
        {statusMessage && <div className="auth-inline-warning"><Icon name="alert-circle" />{statusMessage}</div>}
        <div className="auth-access-label"><span /> ACESSO SEGURO <span /></div>
        <a className="auth-provider-button auth-google-button" href="/api/v1/auth/oidc/login">
          <GoogleMark />
          <span>Continuar com Google</span>
          <Icon name="arrow-right" />
        </a>
        <button className="auth-provider-button auth-github-button" type="button" disabled aria-disabled="true" title="Login GitHub ainda não está habilitado nesta versão">
          <Icon name="github" size={19} />
          <span>Continuar com GitHub</span>
          <small>Em breve</small>
        </button>
        <p className="auth-provider-hint">Use a conta Google vinculada ao seu acesso do Vulpes Work.</p>
        <button className="auth-help-button" type="button" onClick={() => setShowHelp(value => !value)} aria-expanded={showHelp}>
          <Icon name="help-circle" size={18} /> Precisa de ajuda?
        </button>
        {showHelp && <div className="auth-help-panel">
          <b>Não consegue entrar?</b>
          <p>Confirme se está usando a conta Google cadastrada na sua Organização. Novos acessos precisam receber um convite do Owner ou Admin.</p>
        </div>}
      </div>
    </AuthLayout>
  )
}
