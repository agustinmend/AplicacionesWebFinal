import { requestHealth } from './http'

export const djangoApi = {
  getHealth: (signal) => requestHealth(import.meta.env.VITE_DJANGO_API_URL, signal),
}
