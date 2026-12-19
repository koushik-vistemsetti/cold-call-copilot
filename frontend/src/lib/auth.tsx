import {
  createContext, useCallback, useContext, useEffect, useState,
  type ReactNode,
} from 'react'
import { api, clearSession, devLogin, getToken, getUserEmail, setSession } from './api'

interface AuthState {
  user: { id: string; email: string } | null
  loading: boolean
  login: (email: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthState['user']>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = getToken()
    if (!token) {
      setLoading(false)
      return
    }
    api.get<{ id: string; email: string }>('/auth/me')
      .then((me) => setUser(me))
      .catch(() => clearSession())
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email: string) => {
    const token = await devLogin(email)
    setSession(token, email)
    const me = await api.get<{ id: string; email: string }>('/auth/me')
    setUser(me)
  }, [])

  const logout = useCallback(() => {
    clearSession()
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}

export { getUserEmail }
