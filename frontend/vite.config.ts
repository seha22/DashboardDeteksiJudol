import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/auth':     'http://localhost:8000',
      '/scan':     'http://localhost:8000',
      '/reports':  'http://localhost:8000',
      '/audit':    'http://localhost:8000',
      '/users':    'http://localhost:8000',
      '/health':   'http://localhost:8000',
      '/stats':    'http://localhost:8000',
      '/keywords': 'http://localhost:8000',
    },
  },
})
