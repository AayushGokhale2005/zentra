import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { supabase } from '../lib/supabase'

export function AuthCallbackPage() {
  const { user, signInWithSupabase } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')

  useEffect(() => {
    if (!supabase) { setError('Google sign-in is not configured yet'); return }
    supabase.auth.getSession().then(async ({ data, error: sessionError }) => {
      if (sessionError || !data.session) throw sessionError ?? new Error('No Google session was returned')
      await signInWithSupabase(data.session.access_token)
      navigate('/app', { replace: true })
    }).catch((err: unknown) => setError(err instanceof Error ? err.message : 'Unable to complete Google sign-in'))
  }, [navigate, signInWithSupabase])

  if (user) return <Navigate to="/app" replace />
  return <div className="page auth-page"><div className="auth-card auth-callback"><h1>{error ? 'Sign-in unavailable' : 'Signing you in…'}</h1><p className="auth-sub">{error || 'Finishing your secure Google sign-in.'}</p>{error && <a className="btn btn-primary btn-full" href="/signin">Back to sign in</a>}</div></div>
}
