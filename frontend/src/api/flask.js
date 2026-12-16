import { requestHealth, requestJson } from './api'

export const flaskApi = {
  getHealth: (signal) => requestHealth(import.meta.env.VITE_FLASK_API_URL, signal),
  getMe: (token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/auth/me', { token, signal }),
  getCustomers: (query, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/customers?${new URLSearchParams(query)}`, { token, signal }),
  createCustomer: (body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/customers', { token, signal, method: 'POST', body }),
  updateCustomer: (id, body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/customers/${id}`, { token, signal, method: 'PUT', body }),
  getCategories: (token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/product-categories', { token, signal }),
  getProducts: (query, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/products?${new URLSearchParams(query)}`, { token, signal }),
  createProduct: (body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/products', { token, signal, method: 'POST', body }),
  updateProduct: (id, body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/products/${id}`, { token, signal, method: 'PUT', body }),
  updateProductStatus: (id, isActive, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/products/${id}/status`, { token, signal, method: 'PATCH', body: { is_active: isActive } }),
  calculatePrice: (body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/products/calculate-price', { token, signal, method: 'POST', body }),
  getPolicies: (token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/commercial-policies', { token, signal }),
  updatePolicies: (body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/commercial-policies', { token, signal, method: 'PUT', body }),
  getPromotions: (query, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/promotions?${new URLSearchParams(query)}`, { token, signal }),
  createPromotion: (body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/promotions', { token, signal, method: 'POST', body }),
  updatePromotion: (id, body, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/promotions/${id}`, { token, signal, method: 'PUT', body }),
  updatePromotionStatus: (id, isActive, token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, `/promotions/${id}/status`, { token, signal, method: 'PATCH', body: { is_active: isActive } }),
}
