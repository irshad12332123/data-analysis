function Skeleton({ className = '' }: { className?: string }) {
  return <div aria-hidden="true" className={`rounded-md bg-slate-200 motion-safe:animate-pulse dark:bg-slate-700 ${className}`} />
}

const cardClass = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-700 dark:bg-slate-800'

function ChartSkeleton() {
  return <div className={cardClass}>
    <Skeleton className="h-5 w-44" />
    <Skeleton className="mt-2 h-4 w-64 max-w-full" />
    <div className="mt-8 flex h-64 items-end gap-4 border-b border-slate-200 px-3 pb-2 dark:border-slate-700">
      {['h-24', 'h-40', 'h-32', 'h-48', 'h-36', 'h-52', 'h-44'].map((height, index) => <Skeleton key={index} className={`min-w-0 flex-1 ${height}`} />)}
    </div>
  </div>
}

export function DashboardSkeleton() {
  return <div role="status" aria-label="Loading sales analytics" className="space-y-6" aria-busy="true">
    <span className="sr-only">Loading sales analytics…</span>
    <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-hidden="true">
      {Array.from({ length: 4 }, (_, index) => <div key={index} className={cardClass}>
        <div className="flex justify-between gap-3"><Skeleton className="h-4 w-28" /><Skeleton className="h-10 w-10 rounded-xl" /></div>
        <Skeleton className="mt-2 h-8 w-36 max-w-full" />
      </div>)}
    </section>
    <section className={cardClass} aria-hidden="true">
      <Skeleton className="h-5 w-28" />
      <Skeleton className="mt-4 h-4 w-5/6" />
      <Skeleton className="mt-3 h-4 w-2/3" />
      <Skeleton className="mt-3 h-4 w-3/4" />
    </section>
    <div className="grid gap-6 lg:grid-cols-2" aria-hidden="true"><ChartSkeleton /><ChartSkeleton /></div>
    <div aria-hidden="true"><ChartSkeleton /></div>
    <section className={`overflow-hidden ${cardClass}`} aria-hidden="true">
      <Skeleton className="h-5 w-28" />
      <Skeleton className="mt-2 h-4 w-56" />
      <div className="mt-5 space-y-4 border-t border-slate-100 pt-5 dark:border-slate-700">
        {Array.from({ length: 4 }, (_, index) => <div key={index} className="grid grid-cols-3 gap-4 sm:grid-cols-6"><Skeleton className="h-4 w-full" /><Skeleton className="h-4 w-full" /><Skeleton className="h-4 w-full" /><Skeleton className="hidden h-4 w-full sm:block" /><Skeleton className="hidden h-4 w-full sm:block" /><Skeleton className="hidden h-4 w-full sm:block" /></div>)}
      </div>
    </section>
  </div>
}

export function AccountSkeleton() {
  return <main role="status" aria-label="Loading your account" aria-busy="true" className="flex min-h-screen items-center justify-center bg-slate-50 p-6 dark:bg-slate-900">
    <span className="sr-only">Loading your account…</span>
    <div className={`w-full max-w-md ${cardClass}`} aria-hidden="true">
      <Skeleton className="h-11 w-11 rounded-xl" />
      <Skeleton className="mt-5 h-6 w-44" />
      <Skeleton className="mt-3 h-4 w-64 max-w-full" />
      <Skeleton className="mt-8 h-4 w-20" />
      <Skeleton className="mt-2 h-10 w-full rounded-lg" />
      <Skeleton className="mt-5 h-4 w-24" />
      <Skeleton className="mt-2 h-10 w-full rounded-lg" />
      <Skeleton className="mt-7 h-10 w-full rounded-lg" />
    </div>
  </main>
}

export function UsersSkeleton() {
  return <div role="status" aria-label="Loading users" aria-busy="true" className="space-y-4 py-3">
    <span className="sr-only">Loading users…</span>
    {Array.from({ length: 4 }, (_, index) => <div key={index} aria-hidden="true" className="grid grid-cols-2 gap-4 border-b border-slate-100 pb-4 dark:border-slate-700 sm:grid-cols-4">
      <Skeleton className="h-5 w-full" /><Skeleton className="h-5 w-full" /><Skeleton className="hidden h-5 w-16 sm:block" /><Skeleton className="hidden h-8 w-28 sm:block" />
    </div>)}
  </div>
}
