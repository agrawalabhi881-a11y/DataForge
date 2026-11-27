import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

function GoogleMark() { return <svg aria-hidden="true" viewBox="0 0 18 18" className="size-5"><path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.26-.16-1.84H9v3.48h4.84a4.14 4.14 0 0 1-1.8 2.72v2.26h2.92c1.7-1.57 2.68-3.88 2.68-6.62Z"/><path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.34 0-4.32-1.58-5.03-3.71H.96v2.33A9 9 0 0 0 9 18Z"/><path fill="#FBBC05" d="M3.97 10.71A5.41 5.41 0 0 1 3.68 9c0-.59.1-1.17.29-1.71V4.96H.96A9 9 0 0 0 0 9c0 1.45.35 2.82.96 4.04l3.01-2.33Z"/><path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58A8.65 8.65 0 0 0 9 0 9 9 0 0 0 .96 4.96l3.01 2.33C4.68 5.16 6.66 3.58 9 3.58Z"/></svg> }

export default function Login() {
  const { isAuthenticated, isLoading, error, loginWithGoogle, clearError } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  if (isAuthenticated) return <Navigate to="/dashboard" replace />
  const state = location.state as { returnTo?: string } | null
  const googleConfigured = import.meta.env.VITE_GOOGLE_OAUTH_ENABLED === 'true' || import.meta.env.VITE_AUTH_MOCK === 'true'

  const startLogin = () => { clearError(); void loginWithGoogle(state?.returnTo) }

  return <main className="grid min-h-screen lg:grid-cols-[minmax(380px,42%)_1fr]">
    <section className="hidden flex-col justify-between bg-charcoal p-10 text-white lg:flex">
      <div className="flex items-center gap-3"><div className="grid size-9 place-items-center rounded bg-lime font-mono font-semibold text-charcoal">D</div><span className="text-lg font-semibold">DataForge</span></div>
      <div className="max-w-md"><p className="font-mono text-xs uppercase tracking-widest text-lime">Adaptive data platform</p><h1 className="mt-4 text-4xl font-semibold leading-tight">Cybersecurity datasets, prepared for the work ahead.</h1><p className="mt-6 text-sm leading-7 text-white/60">Real data first → Evaluate → Process → Generate if required → Validate → Deliver</p></div>
      <p className="text-xs text-white/35">Secure workspace access</p>
    </section>
    <section className="flex min-h-screen items-center justify-center bg-canvas px-6 py-12">
      <div className="w-full max-w-sm">
        <div className="mb-10 flex items-center gap-3 lg:hidden"><div className="grid size-9 place-items-center rounded bg-lime font-mono font-semibold text-charcoal">D</div><span className="font-semibold">DataForge</span></div>
        <h1 className="text-2xl font-semibold tracking-tight">Sign in to DataForge</h1><p className="mt-2 text-sm text-muted">Use your Google account to continue to the workspace.</p>
        {!googleConfigured && <div className="mt-5 rounded border border-warn/30 bg-warn/5 p-3 text-sm text-warn">Development: Google authentication is not configured. Set <span className="font-mono">VITE_GOOGLE_OAUTH_ENABLED=true</span> for the backend OAuth flow.</div>}
        {error && <div role="alert" className="mt-5 rounded border border-danger/30 bg-danger/5 p-3 text-sm text-danger"><p>{error}</p><button type="button" onClick={startLogin} className="mt-2 font-medium underline">Try again</button></div>}
        <button type="button" disabled={isLoading} onClick={startLogin} className="mt-6 flex h-11 w-full items-center justify-center gap-3 rounded border border-line bg-surface text-sm font-medium shadow-sm hover:bg-white disabled:cursor-not-allowed disabled:opacity-60">
          {isLoading ? <span className="size-4 animate-spin rounded-full border-2 border-line border-t-emerald" /> : <GoogleMark />}<span>{isLoading ? 'Connecting…' : 'Continue with Google'}</span>
        </button>
        {state?.returnTo && <button type="button" onClick={() => navigate(state.returnTo!, { replace: true })} className="mt-4 hidden">Preserved destination</button>}
        <p className="mt-8 text-center text-xs text-muted">Terms · Privacy</p>
      </div>
    </section>
  </main>
}
