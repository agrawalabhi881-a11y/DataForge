import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { authService } from '../services/authService'

export default function AuthCallback() {
  const [search] = useSearchParams()
  const navigate = useNavigate()
  const { isAuthenticated, setSessionUser } = useAuth()
  const [error,setError] = useState<string | null>(null)

  useEffect(() => {
    let active=true
    if (search.get('error')) { setError('Google access was denied or sign-in could not be completed.'); return }
    authService.completeOAuthCallback()
      .then(sessionUser => { if (active) { setSessionUser(sessionUser); navigate(search.get('returnTo') ?? '/dashboard', { replace:true }) } })
      .catch(reason => { if (active) setError(reason instanceof Error ? reason.message : 'Authentication callback failed.') })
    return () => { active=false }
  }, [navigate, search, setSessionUser])

  if (isAuthenticated) return null
  if (error) return <main className="grid min-h-screen place-items-center bg-canvas p-6"><div role="alert" className="w-full max-w-md rounded border border-danger/30 bg-surface p-5"><h1 className="font-semibold">Sign-in could not be completed</h1><p className="mt-2 text-sm text-danger">{error}</p><button onClick={() => navigate('/login',{replace:true})} className="mt-4 h-9 rounded bg-ink px-4 text-sm text-white">Return to login</button></div></main>
  return <main className="grid min-h-screen place-items-center bg-canvas" aria-busy="true"><div className="flex items-center gap-3 text-sm text-muted"><span className="size-5 animate-spin rounded-full border-2 border-line border-t-emerald" />Completing Google sign-in…</div></main>
}
