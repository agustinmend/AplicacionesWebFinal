import { Auth0Provider } from '@auth0/auth0-react'
import { useNavigate } from 'react-router-dom'
import { SessionProvider } from './SessionProvider'
import HomePage from '../pages/HomePage'
import './AuthState.css'

export default function AuthProvider({ children }) {
  const navigate = useNavigate()
  const domain = import.meta.env.VITE_AUTH0_DOMAIN
  const clientId = import.meta.env.VITE_AUTH0_CLIENT_ID
  const audience = import.meta.env.VITE_AUTH0_AUDIENCE

  if (!domain || !clientId || !audience) {
    return <>
      <p className="auth-state__message" role="alert">Configura las variables de Auth0 para habilitar el inicio de sesión.</p>
      <HomePage />
    </>
  }

  return (
    <Auth0Provider
      domain={domain}
      clientId={clientId}
      cacheLocation="memory"
      authorizationParams={{ audience, redirect_uri: window.location.origin, scope: 'openid profile email' }}
      onRedirectCallback={appState => navigate(appState?.returnTo || '/', { replace: true })}
    >
      <SessionProvider>{children}</SessionProvider>
    </Auth0Provider>
  )
}
