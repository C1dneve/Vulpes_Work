import React from 'react'
import ReactDOM from 'react-dom/client'
import './shared/styles/tokens.css'
import './shared/styles/reset.css'
import './shared/styles/global.css'
import './features/auth/auth.css'
import './features/dashboard/dashboard.css'
import App from './app/App'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><App /></React.StrictMode>,
)
