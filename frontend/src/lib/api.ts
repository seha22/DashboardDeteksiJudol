import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/',
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// Global 401 handler — does not redirect (AuthContext handles logout)
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      // Token expired — let caller handle
      delete api.defaults.headers.common['Authorization']
    }
    return Promise.reject(err)
  }
)
