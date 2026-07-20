import { useState } from 'react'
import { startGoogleSignIn } from '../lib/supabase'

export function GoogleSignInButton() {
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function signIn() {
    setError('')
    setLoading(true)
    try {
      await startGoogleSignIn()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start Google sign-in')
      setLoading(false)
    }
  }

  return <div className="google-auth"><button className="btn btn-secondary btn-full google-auth-btn" type="button" onClick={() => void signIn()} disabled={loading}><span className="google-g">G</span>{loading ? 'Redirecting…' : 'Continue with Google'}</button>{error && <p className="form-error">{error}</p>}</div>
}
