import { createContext, useContext, useEffect, useRef, useState } from 'react'
import { useAuth0 } from '@auth0/auth0-react'
import { flaskApi } from '../api/flask'
import { djangoApi } from '../api/django'
import { ApiError } from '../api/ApiError'

const SessionContext = createContext(null)

export function SessionProvider({ children }) {
  const auth0 = useAuth0()
  const [state, setState] = useState({ subject: null, profile: null, loading: false, error: null })
  const [attempt, setAttempt] = useState(0)
  const [signingOut, setSigningOut] = useState(false)
  const [actionError, setActionError] = useState(null)
  const generation = useRef(0)
  const pending = useRef(null)
  const subject = auth0.isAuthenticated && !signingOut ? auth0.user?.sub : null
  const getAccessTokenSilently = auth0.getAccessTokenSilently

  useEffect(() => {
    const current = ++generation.current
    const controller = new AbortController()
    pending.current = controller
    if (!subject) {
      setState({ subject: null, profile: null, loading: false, error: null })
    } else {
      setState({ subject, profile: null, loading: true, error: null })
      async function loadProfile() {
        try {
          const token = await getAccessTokenSilently()
          if (controller.signal.aborted || current !== generation.current) return
          const [flaskProfile, djangoProfile] = await Promise.all([
            flaskApi.getMe(token, controller.signal),
            djangoApi.getMe(token, controller.signal),
          ])
          if (flaskProfile.id !== djangoProfile.id || !Array.isArray(flaskProfile.roles)) {
            throw new Error('Perfil inconsistente entre API.')
          }
          if (!controller.signal.aborted && current === generation.current) {
            setState({ subject, profile: flaskProfile, loading: false, error: null })
          }
        } catch (error) {
          if (!controller.signal.aborted && current === generation.current) {
            setState({ subject, profile: null, loading: false, error: error instanceof ApiError ? error.message : 'No se pudo consultar tu perfil.' })
          }
        }
      }
      loadProfile()
    }
    return () => {
      controller.abort()
      generation.current += 1
    }
  }, [subject, getAccessTokenSilently, attempt])

  async function signIn(returnTo = '/') {
    setActionError(null)
    try {
      await auth0.loginWithRedirect({ appState: { returnTo } })
    } catch {
      setActionError('No se pudo iniciar sesión. Intenta nuevamente.')
    }
  }

  async function signOut() {
    generation.current += 1
    pending.current?.abort()
    setSigningOut(true)
    setState({ subject: null, profile: null, loading: false, error: null })
    setActionError(null)
    try {
      await auth0.logout({ logoutParams: { returnTo: window.location.origin } })
    } catch {
      setActionError('No se pudo completar el cierre de sesión. Vuelve a intentarlo.')
    }
  }

  const profile = subject && state.subject === subject ? state.profile : null
  const rolesClaim = import.meta.env.VITE_AUTH0_ROLES_CLAIM || 'https://api.optica-rio.com/roles'
  const auth0Roles = auth0.user?.[rolesClaim]
  const value = {
    profile,
    permissions: profile && Array.isArray(profile.permissions) ? profile.permissions : [],
    getAccessToken: getAccessTokenSilently,
    roles: profile && Array.isArray(auth0Roles) ? auth0Roles.filter(role => typeof role === 'string') : [],
    isAuthenticated: Boolean(subject),
    isLoading: auth0.isLoading || Boolean(subject && (state.subject !== subject || state.loading)),
    error: actionError || (auth0.error ? 'No se pudo recuperar la sesión.' : state.error),
    signingOut,
    signIn,
    signOut,
    retryProfile: () => setAttempt(value => value + 1),
  }

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}

export function useSession() {
  return useContext(SessionContext)
}
