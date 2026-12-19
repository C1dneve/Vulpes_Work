import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './app/App'
import './shared/styles/reset.css'
import './shared/styles/tokens.css'
import './shared/styles/global.css'
import './features/auth/auth.css'
import './features/dashboard/dashboard.css'

// Remove credentials left by the pre-M1.3 browser client. Current auth never stores a token.
try { window.sessionStorage.removeItem('vulpes-work-session') } catch { /* Storage may be disabled. */ }

// Older releases returned Bearer credentials in the URL fragment. Do not leave
// a legacy token in browser history when an existing user opens the new client.
{
  const current = new URL(window.location.href)
  const fragment = new URLSearchParams(current.hash.replace(/^#/, ''))
  const hadLegacyToken = current.searchParams.has('access_token') || fragment.has('access_token')
  if (hadLegacyToken) {
    current.searchParams.delete('access_token')
    fragment.delete('access_token')
    const nextHash = fragment.toString()
    window.history.replaceState({}, document.title, `${current.pathname}${current.search}${nextHash ? `#${nextHash}` : ''}`)
  }
}

function consumeSensitiveQueryToken(): string | null {
  const pathname = window.location.pathname.replace(/\/+$/, '') || '/'
  if (pathname !== '/verify-email' && pathname !== '/reset-password') return null
  const url = new URL(window.location.href)
  const token = url.searchParams.get('token')
  if (token) {
    // Keep the token only in this module's memory and remove it before React mounts.
    url.searchParams.delete('token')
    window.history.replaceState({}, document.title, `${url.pathname}${url.search}${url.hash}`)
  }
  return token
}

const initialSensitiveToken = consumeSensitiveQueryToken()

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><App initialSensitiveToken={initialSensitiveToken} /></React.StrictMode>,
)
