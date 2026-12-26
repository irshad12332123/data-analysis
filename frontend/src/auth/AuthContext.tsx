import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { authPost, getMe } from '../api/client'
import type { UserProfile } from '../api/types'

interface AuthValue {
  authenticated: boolean
  profile: UserProfile | null
  loading: boolean
  signingOut: boolean
  error: string
  notice: string
  signIn: (email: string, password: string) => Promise<void>
  signUp: (email: string, password: string, name: string) => Promise<void>
  signOut: () => Promise<void>
  refreshProfile: () => Promise<void>
  clearFeedback: () => void
}
const Context = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [authenticated, setAuthenticated] = useState(false)
  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [signingOut, setSigningOut] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const loadProfile = useCallback(async () => {
    setError('')
    const nextProfile = await getMe()
    setProfile(nextProfile)
    setAuthenticated(true)
  }, [])

  const refreshProfile = useCallback(async () => {
    try {
      await loadProfile()
    } catch (cause) {
      setProfile(null)
      if ((cause as { status?: number }).status === 401) { setAuthenticated(false); setError('') }
      else setError((cause as Error).message)
    }
  }, [loadProfile])

  useEffect(() => {
    void refreshProfile().finally(() => setLoading(false))
    const expired = () => { setAuthenticated(false); setProfile(null) }
    window.addEventListener('retaillens:session-expired', expired)
    return () => window.removeEventListener('retaillens:session-expired', expired)
  }, [refreshProfile])

  const signIn = async (email: string, password: string) => {
    setError(''); setNotice('')
    await authPost('login', { email, password })
    await loadProfile()
  }
  const signUp = async (email: string, password: string, name: string) => {
    setError(''); setNotice('')
    const result = await authPost('signup', { email, password, full_name: name })
    if (result.status === 'confirmation_required') setNotice('Check your email to confirm your account, then sign in.')
    else await loadProfile()
  }
  const signOut = async () => {
    if (signingOut) return
    setSigningOut(true)
    try {
      await authPost('logout')
    } catch {
      /* Clear local session state even if remote sign-out fails. */
    } finally {
      setProfile(null)
      setAuthenticated(false)
      setSigningOut(false)
    }
  }
  const clearFeedback = () => { setError(''); setNotice('') }
  return <Context.Provider value={{ authenticated, profile, loading, signingOut, error, notice, signIn, signUp, signOut, refreshProfile, clearFeedback }}>{children}</Context.Provider>
}

export function useAuth() {
  const context = useContext(Context)
  if (!context) throw new Error('AuthProvider is missing')
  return context
}
