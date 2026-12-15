import { useEffect, useState } from 'react'
import { useSession } from '../auth/SessionProvider'
import { toDateTimeInput } from '../utils/dates'

export function initialReportQuery(sortBy = 'reference_date', sortOrder = 'desc') {
  const today = toDateTimeInput(new Date().toISOString()).slice(0, 10)
  return { branch_id: '', date_from: `${today.slice(0, 7)}-01`, date_to: today, search: '', page: 1, limit: 20, sort_by: sortBy, sort_order: sortOrder }
}

export default function useReport(summaryMethod, detailMethod, query) {
  const { getAccessToken } = useSession()
  const [result, setResult] = useState({ status: 'loading', summary: null, items: [], pagination: null, key: '' })
  const [attempt, setAttempt] = useState(0)
  const key = JSON.stringify(query)
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading', error: '', key }))
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const [summary, details] = await Promise.all([summaryMethod(query, token, controller.signal), detailMethod(query, token, controller.signal)])
        if (controller.signal.aborted) return
        setResult({ status: 'success', summary, ...details, key })
      } catch (error) { if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message, key })) }
    }
    load()
    return () => controller.abort()
  }, [summaryMethod, detailMethod, query, key, attempt, getAccessToken])
  return { ...result, status: result.key === key ? result.status : 'loading', retry: () => setAttempt(value => value + 1) }
}
