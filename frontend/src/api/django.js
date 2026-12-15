import { requestHealth, requestJson } from './api'

export const djangoApi = {
  getCashMovements: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/cash/movements?${new URLSearchParams(query)}`, { token, signal }),
  getCashExpenses: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/cash/expenses?${new URLSearchParams(query)}`, { token, signal }),
  registerCashExpense: (body, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, '/cash/expenses', { token, signal, method: 'POST', body }),
  getCashSummary: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/cash/summary?${new URLSearchParams(query)}`, { token, signal }),
  getCashClosings: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/cash/closings?${new URLSearchParams(query)}`, { token, signal }),
  getCashClosing: (id, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/cash/closings/${id}`, { token, signal }),
  registerCashClosing: (body, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, '/cash/closings', { token, signal, method: 'POST', body }),
  getHealth: (signal) => requestHealth(import.meta.env.VITE_DJANGO_API_URL, signal),
  getMe: (token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, '/auth/me', { token, signal }),
}
