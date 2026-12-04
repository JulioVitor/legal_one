import { createContext, useContext, useState, ReactNode } from 'react'
import { apiFetch, setAccessToken } from './api'

interface UserClaims {
  sub: string
  org?: string
  mid?: string
  scope?: string
}

interface AuthContextValue {
  user: UserClaims | null
  isAuthenticated: boolean
  isPlatformAdmin: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

function parseJwt(token: string): UserClaims {
  const payload = JSON.parse(atob(token.split('.')[1]))
  return {
    sub: payload.sub,
    org: payload.org,
    mid: payload.mid,
    scope: payload.scope,
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserClaims | null>(null)

  const login = async (email: string, password: string) => {
    const data = await apiFetch<{ access_token: string }>(
      '/auth/login',
      {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      },
      false,
    )
    setAccessToken(data.access_token)
    setUser(parseJwt(data.access_token))
  }

  const logout = async () => {
    try {
      await apiFetch('/auth/logout', { method: 'POST' })
    } catch {
      // ignore
    }
    setAccessToken(null)
    setUser(null)
  }

  const isPlatformAdmin = user?.scope === 'platform'

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        isPlatformAdmin,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}