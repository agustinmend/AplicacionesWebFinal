import { requestHealth, requestJson } from './http'

export const djangoApi = {
  getHealth: (signal) => requestHealth(import.meta.env.VITE_DJANGO_API_URL, signal),
  getMe: (token, signal) => requestJson(import.meta.env.VITE_DJANGO_API_URL, '/auth/me', { token, signal }),
}
