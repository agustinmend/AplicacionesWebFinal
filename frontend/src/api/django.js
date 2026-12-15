import { requestHealth, requestJson } from './api'

export const djangoApi = {
  getProfitsReport: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/profits?${new URLSearchParams(query)}`, { token, signal }),
  getProfitDetails: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/profits/details?${new URLSearchParams(query)}`, { token, signal }),
  getInventoryReport: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/inventory?${new URLSearchParams(query)}`, { token, signal }),
  getInventoryReportDetails: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/inventory/details?${new URLSearchParams(query)}`, { token, signal }),
  getInventoryReportMovements: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/inventory/movements?${new URLSearchParams(query)}`, { token, signal }),
  getFinancialReport: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/financial?${new URLSearchParams(query)}`, { token, signal }),
  getFinancialDetails: (query, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/financial/details?${new URLSearchParams(query)}`, { token, signal }),
  getFinancialClosing: (id, token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, `/reports/financial/closings/${id}`, { token, signal }),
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
