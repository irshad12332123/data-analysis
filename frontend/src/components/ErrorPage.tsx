import { useState } from 'react'
import { AlertTriangle, ArrowLeft, BarChart3, Moon, Sun } from 'lucide-react'

interface ErrorPageProps {
  statusCode?: number
  title?: string
  message?: string
  onNavigateHome: () => void
}

export function ErrorPage({
  statusCode = 404,
  title = 'Page not found',
  message = 'The page you requested does not exist.',
  onNavigateHome,
}: ErrorPageProps) {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const toggleTheme = () => {
    const next = !dark
    document.documentElement.classList.toggle('dark', next)
    setDark(next)
    try { localStorage.setItem('retaillens-theme', next ? 'dark' : 'light') } catch { /* Storage may be unavailable. */ }
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-900">
      <header className="border-b border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-800">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <button type="button" onClick={onNavigateHome} className="flex items-center gap-3 text-left">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-teal-600 to-teal-700 text-white shadow-sm">
              <BarChart3 className="h-5 w-5" />
            </span>
            <span>
              <span className="block text-lg font-bold tracking-tight text-ink dark:text-slate-100">RetailLens</span>
              <span className="block text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500 dark:text-slate-400">Sales Analytics</span>
            </span>
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${dark ? 'light' : 'dark'} mode`}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 shadow-sm transition hover:bg-slate-100 dark:border-slate-600 dark:bg-slate-700/70 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </header>

      <main className="mx-auto flex max-w-xl items-center justify-center px-4 py-20 sm:px-6">
        <section className="w-full rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm dark:border-slate-700 dark:bg-slate-800">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-amber-50 text-amber-600 dark:bg-amber-900/40 dark:text-amber-300">
            <AlertTriangle className="h-6 w-6" aria-hidden="true" />
          </div>
          <p className="mt-4 text-xs font-semibold uppercase tracking-[0.2em] text-teal-700 dark:text-teal-300">Error {statusCode}</p>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-ink dark:text-slate-100">{title}</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{message}</p>
          <div className="mt-6 flex justify-center">
            <button
              type="button"
              onClick={onNavigateHome}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-teal-800"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to dashboard
            </button>
          </div>
        </section>
      </main>
    </div>
  )
}
