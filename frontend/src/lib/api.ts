import axios from 'axios'

export const SESSION_TOKEN_KEY = 'auth_token'
export const SESSION_USER_KEY = 'auth_user'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/',
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT on every request. Defaults headers can race with the first
// page fetch after login / refresh; sessionStorage is the source of truth.
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(SESSION_TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Global 401 handler — does not redirect (AuthContext handles logout)
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      delete api.defaults.headers.common['Authorization']
    }
    return Promise.reject(err)
  }
)
