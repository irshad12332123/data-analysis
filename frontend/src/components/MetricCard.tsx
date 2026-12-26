import type { ReactNode } from 'react'

interface MetricCardProps {
  label: string
  value: string
  icon: ReactNode
  tone: string
}

export function MetricCard({ label, value, icon, tone }: MetricCardProps) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-700 dark:bg-slate-800">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-ink dark:text-slate-100">{value}</p>
        </div>
        <div className={`rounded-xl p-2.5 ${tone}`} aria-hidden="true">{icon}</div>
      </div>
    </article>
  )
}

