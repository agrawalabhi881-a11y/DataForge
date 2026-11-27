import { api } from '../api/client'
import type { User } from '../types'

interface AuthUserResponse {
  id: string
  name?: string
  display_name?: string
  email: string
  avatarUrl?: string
  avatar_url?: string
  picture?: string
}

const mockMode = import.meta.env.VITE_AUTH_MOCK === 'true'
const googleOAuthEnabled = import.meta.env.VITE_GOOGLE_OAUTH_ENABLED === 'true'

function mapUser(value: AuthUserResponse): User {
  return {
    id: value.id,
    name: value.name ?? value.display_name ?? value.email,
    email: value.email,
    avatarUrl: value.avatarUrl ?? value.avatar_url ?? value.picture,
  }
}

export const authService = {
  async restoreSession(): Promise<User | null> {
    if (mockMode) {
      const stored = sessionStorage.getItem('dataforge.mockUser')
      return stored ? mapUser(JSON.parse(stored)) : null
    }
    // ASSUMED / unconfirmed: backend session restoration endpoint.
    try {
      const response = await api.get<AuthUserResponse>('/auth/me')
      return mapUser(response.data)
    } catch (error: unknown) {
      if (typeof error === 'object' && error !== null && 'response' in error) {
        const status = (error as { response?: { status?: number } }).response?.status
        if (status === 401) return null
      }
      throw error
    }
  },

  async loginWithGoogle(returnTo: string): Promise<void> {
    if (mockMode) {
      const mockUser: AuthUserResponse = { id: 'dev-user', name: 'Development User', email: 'developer@dataforge.local', avatarUrl: undefined }
      sessionStorage.setItem('dataforge.mockUser', JSON.stringify(mockUser))
      window.location.assign(`/auth/callback?mock=true&returnTo=${encodeURIComponent(returnTo)}`)
      return
    }
    if (!googleOAuthEnabled) throw new Error('Google sign-in is not configured. Set VITE_GOOGLE_OAUTH_ENABLED=true and connect the backend OAuth endpoint.')

    // ASSUMED / unconfirmed: backend starts Google OAuth and returns the browser to /auth/callback.
    const oauthUrl = new URL('/auth/google', api.defaults.baseURL)
    oauthUrl.searchParams.set('returnTo', `/auth/callback?returnTo=${encodeURIComponent(returnTo)}`)
    window.location.assign(oauthUrl.toString())
  },

  async completeOAuthCallback(): Promise<User> {
    if (mockMode) {
      const stored = sessionStorage.getItem('dataforge.mockUser')
      if (!stored) throw new Error('Mock authentication session was not created.')
      return mapUser(JSON.parse(stored))
    }
    // ASSUMED / unconfirmed: backend establishes an httpOnly cookie before redirecting here.
    const response = await api.get<AuthUserResponse>('/auth/me')
    return mapUser(response.data)
  },

  async logout(): Promise<void> {
    sessionStorage.removeItem('dataforge.mockUser')
    if (!mockMode) {
      // ASSUMED / unconfirmed: backend clears the authentication cookie.
      await api.post('/auth/logout')
    }
  },
}
