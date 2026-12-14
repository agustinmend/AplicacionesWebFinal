import { requestHealth, requestJson } from './api'

export const flaskApi = {
  getHealth: (signal) => requestHealth(import.meta.env.VITE_FLASK_API_URL, signal),
  getMe: (token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/auth/me', { token, signal }),
  getCustomers: (query, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/customers?${new URLSearchParams(query)}`, { token, signal }),
  createCustomer: (body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/customers', { token, signal, method: 'POST', body }),
  updateCustomer: (id, body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/customers/${id}`, { token, signal, method: 'PUT', body }),
}
