import type { ReactNode } from 'react'

type Props = { children: ReactNode }

export function AuthLayout({ children }: Props) {
  return (
    <main className="auth-page">
      <div className="auth-page-tools">
        <span className="auth-environment"><i /> Plataforma Vulpes Work</span>
      </div>
      <section className="auth-frame" aria-label="Acesso ao Vulpes Work">
        <div className="auth-art-panel" aria-label="Identidade visual Vulpes Work">
          <div className="auth-art-orbit auth-art-orbit-one" />
          <div className="auth-art-orbit auth-art-orbit-two" />
          <div className="auth-art-glow auth-art-glow-orange" />
          <div className="auth-art-glow auth-art-glow-blue" />
          <div className="auth-art-grid" />
          <img className="auth-fox-emblem" src="/vulpes-emblem.png" alt="Raposa Vulpes Work" />
          <div className="auth-art-caption">
            <span>WORKSPACE INTELIGENTE</span>
            <h2>Transforme trabalho em resultados.</h2>
            <p>Conectando equipes. Automatizando processos. Entregando resultados.</p>
          </div>
          <div className="auth-art-footer"><span /> <b>VULPES WORK</b><small>PLATAFORMA DE EXECUÇÃO</small></div>
        </div>
        <div className="auth-panel">
          <div className="auth-panel-inner">
            <div className="auth-brand-lockup">
              <span className="auth-brand-symbol">V</span>
              <span>Vulpes <b>Work</b></span>
            </div>
            {children}
            <div className="auth-panel-footer">
              <span>© {new Date().getFullYear()} Vulpes Work</span>
              <span>Seguro · Self-hosted · Multi-organização</span>
            </div>
          </div>
        </div>
      </section>
      <p className="auth-page-note">Sua operação, suas equipes e seus resultados em um só lugar.</p>
    </main>
  )
}
