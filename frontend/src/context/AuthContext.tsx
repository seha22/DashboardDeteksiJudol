import React, { createContext, useContext, useState, useCallback, useEffect } from 'react'
import { api, SESSION_TOKEN_KEY, SESSION_USER_KEY } from '../lib/api'

export type Role = 'admin' | 'operator' | 'auditor'

interface AuthUser {
  username: string
  role: Role
}

interface AuthContextValue {
  token: string | null
  user: AuthUser | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  // Restore from sessionStorage on mount so refresh doesn't log out.
  // sessionStorage is tab-scoped — cleared when the tab/browser closes.
  const [token, setToken] = useState<string | null>(
    () => sessionStorage.getItem(SESSION_TOKEN_KEY)
  )
  const [user, setUser] = useState<AuthUser | null>(() => {
    const raw = sessionStorage.getItem(SESSION_USER_KEY)
    return raw ? (JSON.parse(raw) as AuthUser) : null
  })

  // Keep axios header in sync whenever token changes (including on first mount)
  useEffect(() => {
    if (token) {
      api.defaults.headers.common['Authorization'] = `Bearer ${token}`
    } else {
      delete api.defaults.headers.common['Authorization']
    }
  }, [token])

  const login = useCallback(async (username: string, password: string) => {
    const resp = await api.post<{ access_token: string; role: Role; username: string }>(
      '/auth/login',
      { username, password }
    )
    const { access_token, role, username: uname } = resp.data
    sessionStorage.setItem(SESSION_TOKEN_KEY, access_token)
    sessionStorage.setItem(SESSION_USER_KEY, JSON.stringify({ username: uname, role }))
    api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`
    setToken(access_token)
    setUser({ username: uname, role })
  }, [])

  const logout = useCallback(() => {
    sessionStorage.removeItem(SESSION_TOKEN_KEY)
    sessionStorage.removeItem(SESSION_USER_KEY)
    delete api.defaults.headers.common['Authorization']
    setToken(null)
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ token, user, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
