import { useState } from 'react'
import { BarChart3, Eye, EyeOff, Loader2, Lock, LogIn, Mail, Moon, Sun, User, UserPlus } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'

export function AuthForm() {
  const { signIn, signUp, error: authError, notice, clearFeedback } = useAuth()
  const [signup, setSignup] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))

  const toggleTheme = () => {
    const next = !dark
    document.documentElement.classList.toggle('dark', next)
    setDark(next)
    try { localStorage.setItem('retaillens-theme', next ? 'dark' : 'light') } catch { /* Storage may be unavailable. */ }
  }

  const switchMode = (nextSignup: boolean) => {
    setSignup(nextSignup)
    setError('')
    clearFeedback()
  }

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    if (pending) return
    setPending(true)
    setError('')
    try {
      if (signup) await signUp(email.trim(), password, name)
      else await signIn(email.trim(), password)
    } catch (cause) {
      setError((cause as Error).message)
    } finally {
      setPending(false)
    }
  }

  const inputClass =
    'mt-1.5 w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-3 text-sm text-ink placeholder:text-slate-400 outline-none transition focus:border-accent focus:ring-2 focus:ring-teal-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500 dark:focus:border-teal-500 dark:focus:ring-teal-900'

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-gradient-to-br from-slate-50 via-slate-50 to-teal-50/70 p-4 dark:from-slate-900 dark:via-slate-900 dark:to-teal-900/25">
      <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-teal-500/10 blur-3xl dark:bg-teal-400/10" aria-hidden="true" />
      <div className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-teal-600/10 blur-3xl dark:bg-teal-500/10" aria-hidden="true" />

      <button
        type="button"
        disabled={pending}
        onClick={toggleTheme}
        aria-label={`Switch to ${dark ? 'light' : 'dark'} mode`}
        title={`Switch to ${dark ? 'light' : 'dark'} mode`}
        className="absolute right-6 top-6 inline-flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-white/85 text-slate-600 shadow-sm backdrop-blur-md transition hover:bg-slate-100 hover:text-ink disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800/85 dark:text-slate-200 dark:hover:bg-slate-700"
      >
        {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
      </button>

      <div inert={pending} className="relative w-full max-w-md rounded-2xl border border-slate-200 bg-white/95 p-7 shadow-lg shadow-slate-200/70 backdrop-blur-md dark:border-slate-700 dark:bg-slate-800/95 dark:shadow-black/30 sm:p-8">
        <div className="mb-6 flex items-center gap-3.5">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-accent ring-1 ring-teal-200/70 dark:bg-teal-900/50 dark:text-teal-300 dark:ring-teal-800">
            <BarChart3 className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-ink dark:text-slate-100">RetailLens</h1>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500 dark:text-slate-400">Sales Analytics</p>
          </div>
        </div>

        <p className="mb-5 text-sm text-slate-500 dark:text-slate-400">
          {signup ? 'Create an account to access sales analytics and insights.' : 'Welcome back. Sign in to continue to your dashboard.'}
        </p>

        <div className="mb-6 grid grid-cols-2 gap-1.5 rounded-xl border border-slate-200 bg-slate-100/80 p-1 backdrop-blur-sm dark:border-slate-700 dark:bg-slate-900/70">
          <button
            type="button"
            disabled={pending}
            onClick={() => switchMode(false)}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
              !signup
                ? 'bg-white/95 text-teal-800 shadow-sm ring-1 ring-slate-200/90 backdrop-blur-sm dark:bg-slate-800/95 dark:text-teal-300 dark:ring-slate-600'
                : 'text-slate-600 hover:bg-white/60 hover:text-ink dark:text-slate-400 dark:hover:bg-slate-800/50 dark:hover:text-slate-200'
            }`}
          >
            <LogIn className="h-4 w-4" aria-hidden="true" />
            Sign in
          </button>
          <button
            type="button"
            disabled={pending}
            onClick={() => switchMode(true)}
            className={`inline-flex items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
              signup
                ? 'bg-white/95 text-teal-800 shadow-sm ring-1 ring-slate-200/90 backdrop-blur-sm dark:bg-slate-800/95 dark:text-teal-300 dark:ring-slate-600'
                : 'text-slate-600 hover:bg-white/60 hover:text-ink dark:text-slate-400 dark:hover:bg-slate-800/50 dark:hover:text-slate-200'
            }`}
          >
            <UserPlus className="h-4 w-4" aria-hidden="true" />
            Sign up
          </button>
        </div>

        <form onSubmit={submit}>
          <fieldset disabled={pending} className="space-y-4">
          {signup && (
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-200">
              Full name <span className="font-normal text-slate-400">(optional)</span>
              <span className="relative block">
                <User className="pointer-events-none absolute left-3.5 top-4 h-4 w-4 text-slate-400" aria-hidden="true" />
                <input autoComplete="name" placeholder="Jane Doe" value={name} onChange={e => setName(e.target.value)} className={inputClass} />
              </span>
            </label>
          )}

          <label className="block text-sm font-medium text-slate-700 dark:text-slate-200">
            Email
            <span className="relative block">
              <Mail className="pointer-events-none absolute left-3.5 top-4 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input type="email" autoComplete="email" required placeholder="you@example.com" value={email} onChange={e => setEmail(e.target.value)} className={inputClass} />
            </span>
          </label>

          <label className="block text-sm font-medium text-slate-700 dark:text-slate-200">
            Password
            <span className="relative block">
              <Lock className="pointer-events-none absolute left-3.5 top-4 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                type={showPassword ? 'text' : 'password'}
                autoComplete={signup ? 'new-password' : 'current-password'}
                minLength={6}
                required
                placeholder="At least 6 characters"
                value={password}
                onChange={e => setPassword(e.target.value)}
                className={`${inputClass} pr-10`}
              />
              <button
                type="button"
                onClick={() => setShowPassword(current => !current)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="absolute right-2.5 top-3 rounded-lg p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-200"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </span>
          </label>

          {(error || authError) && (
            <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100">
              {error || authError}
            </p>
          )}
          {notice && (
            <p role="status" className="rounded-xl border border-teal-200/80 bg-teal-50/90 p-3 text-sm text-teal-800 backdrop-blur-sm dark:border-teal-800/70 dark:bg-teal-900/40 dark:text-teal-200">
              {notice}
            </p>
          )}

          <button
            type="submit"
            disabled={pending}
            aria-busy={pending}
            className="mt-2 inline-flex w-full items-center justify-center gap-2 rounded-xl border border-teal-600/50 bg-teal-700/90 px-4 py-2.5 text-sm font-semibold text-white shadow-sm ring-1 ring-inset ring-white/20 backdrop-blur-sm transition hover:bg-teal-800/95 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {pending ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            ) : signup ? (
              <UserPlus className="h-4 w-4" aria-hidden="true" />
            ) : (
              <LogIn className="h-4 w-4" aria-hidden="true" />
            )}
            <span>{pending ? (signup ? 'Creating account…' : 'Signing in…') : signup ? 'Create account' : 'Sign in'}</span>
          </button>
          </fieldset>
        </form>
      </div>
      {pending && (
        <div
          role="status"
          aria-live="polite"
          aria-label={signup ? 'Creating account' : 'Signing in'}
          className="fixed inset-0 z-50 cursor-wait bg-slate-900/15 backdrop-blur-[1px] dark:bg-slate-900/50"
        />
      )}
    </main>
  )
}
