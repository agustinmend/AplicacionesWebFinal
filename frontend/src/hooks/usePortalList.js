import { useEffect, useState } from 'react'
import { useSession } from '../auth/SessionProvider'

export default function usePortalList(method, query) {
  const { getAccessToken } = useSession()
  const [state, setState] = useState({ status: 'loading', items: [], pagination: null })
  const [attempt, setAttempt] = useState(0)
  const key = JSON.stringify(query)
  useEffect(() => {
    const controller = new AbortController()
    setState({ status: 'loading', items: [], pagination: null, key })
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await method(query, token, controller.signal)
        if (!controller.signal.aborted) setState({ ...data, status: 'success', key })
      } catch (error) {
        if (!controller.signal.aborted) setState({ status: 'error', error: error.message, items: [], key })
      }
    }
    load()
    return () => controller.abort()
  }, [method, query, key, attempt, getAccessToken])
  return { ...(state.key === key ? state : { status: 'loading', items: [] }), retry: () => setAttempt(value => value + 1) }
}
