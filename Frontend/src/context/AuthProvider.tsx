import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import type { User } from '../types'
import { AuthContext } from './AuthContext'
import { authService } from '../services/authService'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()

  useEffect(() => {
    let active = true
    authService.restoreSession()
      .then(sessionUser => { if (active) setUser(sessionUser) })
      .catch(() => { if (active) setUser(null) })
      .finally(() => { if (active) setIsLoading(false) })
    return () => { active = false }
  }, [])

  useEffect(() => {
    const onUnauthorized = () => {
      setUser(null)
      queryClient.clear()
      const returnTo = `${location.pathname}${location.search}`
      if (location.pathname !== '/login') navigate('/login', { replace: true, state: { returnTo } })
    }
    window.addEventListener('dataforge:unauthorized', onUnauthorized)
    return () => window.removeEventListener('dataforge:unauthorized', onUnauthorized)
  }, [location.pathname, location.search, navigate, queryClient])

  const loginWithGoogle = useCallback(async (returnTo?: string) => {
    setError(null)
    setIsLoading(true)
    try { await authService.loginWithGoogle(returnTo ?? location.pathname + location.search) }
    catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not start Google sign-in.')
      setIsLoading(false)
    }
  }, [location.pathname, location.search])

  const logout = useCallback(async () => {
    setIsLoading(true)
    await authService.logout().catch(() => undefined)
    setUser(null)
    setError(null)
    queryClient.clear()
    localStorage.removeItem('dataforge.authCredential')
    setIsLoading(false)
    navigate('/login', { replace: true })
  }, [navigate, queryClient])

  return <AuthContext.Provider value={{ user, isAuthenticated: Boolean(user), isLoading, error, loginWithGoogle, logout, clearError: () => setError(null), setSessionUser: setUser }}>{children}</AuthContext.Provider>
}
