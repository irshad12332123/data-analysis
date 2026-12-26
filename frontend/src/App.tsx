import { useCallback, useEffect, useMemo, useState } from 'react'
import { AlertCircle, BarChart3, CalendarDays, CircleDollarSign, Loader2, LogOut, Moon, Package, RefreshCw, RotateCcw, ShieldCheck, ShoppingCart, Sun, TrendingUp, User, Users } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { getDashboard, getDatasets, getFilters, getReport } from './api/client'
import type { DashboardResponse, Dataset, FiltersResponse, UploadSummary, UserProfile } from './api/types'
import { useAuth } from './auth/AuthContext'
import { AuthForm } from './components/AuthForm'
import { AdminUsersModal } from './components/AdminUsersModal'
import { ChartCard } from './components/ChartCard'
import { DatasetUpload } from './components/DatasetUpload'
import { ErrorPage } from './components/ErrorPage'
import { MetricCard } from './components/MetricCard'
import { AccountSkeleton, DashboardSkeleton } from './components/Skeletons'

const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })
const number = new Intl.NumberFormat('en-IN')
const categoryColors = ['#0f766e', '#2563eb', '#7c3aed', '#ea580c', '#be123c', '#475569']
const sampleDatasetId = '00000000-0000-0000-0000-000000000001'

function formatMonth(month: string) {
  const date = new Date(`${month}-01T00:00:00`)
  return date.toLocaleDateString('en-IN', { month: 'short', year: '2-digit' })
}

function EmptyChart({ message = 'No matching records for this selection.' }: { message?: string }) {
  return <div className="flex h-64 items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-500 dark:bg-slate-900 dark:text-slate-400">{message}</div>
}

export default function App() {
  const [pathname, setPathname] = useState(() => window.location.pathname)
  const { authenticated, profile, loading, signingOut, error, refreshProfile, signOut } = useAuth()

  useEffect(() => {
    const syncPath = () => setPathname(window.location.pathname)
    window.addEventListener('popstate', syncPath)
    return () => window.removeEventListener('popstate', syncPath)
  }, [])

  const navigateHome = () => {
    if (window.location.pathname !== '/') window.history.pushState({}, '', '/')
    setPathname('/')
  }

  if (pathname !== '/' && pathname !== '/index.html') {
    return (
      <ErrorPage
        statusCode={404}
        title="Page not found"
        message={`The route "${pathname}" does not exist in RetailLens.`}
        onNavigateHome={navigateHome}
      />
    )
  }

  if (loading || (authenticated && !profile && !error)) return <AccountSkeleton />
  if (!authenticated) return <AuthForm />
  if (!profile) return (
    <>
      <main inert={signingOut} className="flex min-h-screen items-center justify-center bg-slate-50 p-6 dark:bg-slate-900">
        <div className="rounded-2xl bg-white p-6 text-center dark:bg-slate-800">
          <h1 className="font-semibold">Unable to load your account</h1>
          <p role="alert" className="my-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100">{error}</p>
          <button disabled={signingOut} onClick={() => void refreshProfile()} className="mr-2 rounded-lg bg-teal-700 px-3 py-2 text-white disabled:opacity-60">Retry</button>
          <button type="button" disabled={signingOut} aria-busy={signingOut} onClick={() => void signOut()} className="inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 disabled:cursor-not-allowed disabled:opacity-60">
            {signingOut && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            <span>{signingOut ? 'Signing out…' : 'Sign out'}</span>
          </button>
        </div>
      </main>
      {signingOut && <SignOutOverlay />}
    </>
  )
  return <Dashboard key={profile.id} profile={profile} />
}

function SignOutOverlay() {
  return (
    <div role="status" aria-live="polite" className="fixed inset-0 z-50 flex cursor-wait items-center justify-center bg-slate-900/25 backdrop-blur-[2px] dark:bg-slate-900/60">
      <div className="inline-flex items-center gap-2.5 rounded-xl border border-slate-200 bg-white/95 px-4 py-3 text-sm font-medium text-ink shadow-lg backdrop-blur-md dark:border-slate-700 dark:bg-slate-800/95 dark:text-slate-100">
        <Loader2 className="h-4 w-4 animate-spin text-teal-700 dark:text-teal-300" aria-hidden="true" />
        <span>Signing out…</span>
      </div>
    </div>
  )
}

function Dashboard({ profile }: { profile: UserProfile }) {
  const { signOut, signingOut } = useAuth()
  const [adminOpen, setAdminOpen] = useState(false)
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [datasetError, setDatasetError] = useState('')
  const [datasetId, setDatasetId] = useState(sampleDatasetId)
  const [filterOptions, setFilterOptions] = useState<FiltersResponse | null>(null)
  const [filtersError, setFiltersError] = useState('')
  const [filters, setFilters] = useState({ dataset_id: sampleDatasetId, start_date: '', end_date: '', category: '' })
  const [data, setData] = useState<DashboardResponse | null>(null)
  const [dataError, setDataError] = useState('')
  const [loading, setLoading] = useState(true)
  const [retry, setRetry] = useState(0)
  const [reportLoading, setReportLoading] = useState(false)
  const [reportError, setReportError] = useState('')
  const [darkMode, setDarkMode] = useState(() => document.documentElement.classList.contains('dark'))

  const toggleTheme = () => {
    const next = !darkMode
    document.documentElement.classList.toggle('dark', next)
    setDarkMode(next)
    try { localStorage.setItem('retaillens-theme', next ? 'dark' : 'light') } catch { /* Storage may be unavailable. */ }
  }

  const themeToggle = <button type="button" onClick={toggleTheme} aria-label={`Switch to ${darkMode ? 'light' : 'dark'} mode`} title={`Switch to ${darkMode ? 'light' : 'dark'} mode`} className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 shadow-sm transition hover:bg-slate-100 hover:text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent dark:border-slate-600 dark:bg-slate-700/70 dark:text-slate-200 dark:hover:bg-slate-700">{darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>

  const chartGrid = darkMode ? '#334155' : '#e2e8f0'
  const chartMuted = darkMode ? '#94a3b8' : '#64748b'
  const chartStrong = darkMode ? '#cbd5e1' : '#475569'
  const chartColors = darkMode ? ['#2dd4bf', '#60a5fa', '#a78bfa', '#fb923c', '#fb7185', '#94a3b8'] : categoryColors
  const tooltipStyle = { backgroundColor: darkMode ? '#1e293b' : '#ffffff', borderColor: darkMode ? '#475569' : '#e2e8f0', borderRadius: 8, color: darkMode ? '#f1f5f9' : '#172033' }

  const loadOptions = useCallback(async (selectedId: string, signal?: AbortSignal) => {
    setFiltersError('')
    try {
      const result = await getFilters(selectedId, signal)
      if (signal?.aborted) return
      setFilterOptions(result)
      setFilters({ dataset_id: selectedId, start_date: result.min_date ?? '', end_date: result.max_date ?? '', category: '' })
    } catch (error) {
      if ((error as Error).name !== 'AbortError') setFiltersError((error as Error).message)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    void loadOptions(datasetId, controller.signal)
    return () => controller.abort()
  }, [datasetId, loadOptions, retry])

  useEffect(() => {
    const controller = new AbortController()
    void getDatasets(controller.signal).then((result) => setDatasets(result.datasets))
      .catch((error: Error) => { if (error.name !== 'AbortError') setDatasetError(error.message) })
    return () => controller.abort()
  }, [retry])

  useEffect(() => {
    if (!filterOptions || filters.dataset_id !== datasetId) return
    const controller = new AbortController()
    setLoading(true)
    setDataError('')
    setData(null)
    void getDashboard(filters, controller.signal)
      .then(setData)
      .catch((error: Error) => {
        if (error.name !== 'AbortError') {
          setDataError(error.message)
          setData(null)
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [filters, datasetId, filterOptions])

  const selectDataset = (id: string) => {
    setLoading(true)
    setData(null)
    setDataError('')
    setFilterOptions(null)
    setFilters({ dataset_id: id, start_date: '', end_date: '', category: '' })
    setDatasetId(id)
  }

  const afterUpload = (summary: UploadSummary) => {
    selectDataset(summary.dataset_id)
    setDatasetError('')
    void getDatasets().then((result) => setDatasets(result.datasets)).catch((error: Error) => setDatasetError(error.message))
  }

  const generateReport = async () => {
    setReportLoading(true); setReportError('')
    try {
      const blob = await getReport(filters)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `RetailLens_Sales_Report_${filters.start_date || 'all'}_${filters.end_date || 'all'}.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (error) { setReportError((error as Error).message) }
    finally { setReportLoading(false) }
  }

  const reset = () => {
    if (!filterOptions) return
    setFilters({ dataset_id: datasetId, start_date: filterOptions.min_date ?? '', end_date: filterOptions.max_date ?? '', category: '' })
  }

  const empty = data && data.kpis.orders === 0
  const activeDataset = datasets.find((item) => item.id === datasetId)
  const synthetic = activeDataset?.is_synthetic ?? datasetId === sampleDatasetId
  const activeDescription = useMemo(() => {
    if (!filterOptions) return 'Waiting for the database date range'
    if (!filters.start_date || !filters.end_date) return 'No dated records in this dataset'
    return `${filters.start_date} to ${filters.end_date}${filters.category ? ` · ${filters.category}` : ' · All categories'}`
  }, [filters])

  if (filtersError) {
    return (
      <main className="relative flex min-h-screen items-center justify-center bg-slate-50 p-6 dark:bg-slate-900">
        <div className="absolute right-6 top-6">{themeToggle}</div>
        <div className="max-w-md rounded-2xl border border-red-200 bg-white p-7 text-center shadow-sm dark:border-red-900 dark:bg-slate-800">
          <AlertCircle className="mx-auto h-10 w-10 text-red-500" />
          <h1 className="mt-4 text-xl font-semibold text-ink dark:text-slate-100">RetailLens needs the backend</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{filtersError}</p>
          <button onClick={() => setRetry((value) => value + 1)} className="mt-5 inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-teal-800">
            <RefreshCw className="h-4 w-4" /> Retry connection
          </button>
        </div>
      </main>
    )
  }

  const dashboard = data ?? { kpis: { revenue: 0, orders: 0, units: 0, average_order_value: 0 }, monthly_revenue: [], category_revenue: [], top_products: [], recent_sales: [] }

  return (
    <>
    <div inert={signingOut} className="min-h-screen bg-slate-50 dark:bg-slate-900">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur-md dark:border-slate-700 dark:bg-slate-800/95">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-teal-600 to-teal-700 text-white shadow-sm"><BarChart3 className="h-5 w-5" /></div>
            <div>
              <p className="text-lg font-bold tracking-tight text-ink dark:text-slate-100">RetailLens</p>
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500 dark:text-slate-400">Sales Analytics</p>
            </div>
          </div>
          <nav aria-label="Account and display controls" className="flex flex-wrap items-center gap-2.5">
            <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50/80 py-1 pl-2.5 pr-1.5 dark:border-slate-600 dark:bg-slate-900/70">
              <User className="h-4 w-4 text-slate-500 dark:text-slate-400" aria-hidden="true" />
              <span className="max-w-32 truncate text-sm font-medium text-slate-700 dark:text-slate-200" title={profile.email}>{profile.full_name || profile.email}</span>
              <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-xs font-semibold capitalize text-teal-800 dark:bg-teal-900/60 dark:text-teal-200">
                {profile.role === 'admin' && <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />}
                {profile.role}
              </span>
            </div>
            <span className="hidden h-5 w-px bg-slate-200 dark:bg-slate-700 sm:block" aria-hidden="true" />
            {profile.role === 'admin' && (
              <button type="button" onClick={() => setAdminOpen(true)} className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 shadow-sm transition hover:border-teal-300 hover:bg-teal-50/60 hover:text-teal-800 dark:border-slate-600 dark:bg-slate-700/70 dark:text-slate-200 dark:hover:border-teal-600 dark:hover:bg-teal-900/40">
                <Users className="h-4 w-4 text-teal-700 dark:text-teal-300" aria-hidden="true" />
                <span>Manage roles</span>
              </button>
            )}
            <button type="button" disabled={signingOut} aria-busy={signingOut} onClick={() => void signOut()} className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 shadow-sm transition hover:border-red-200 hover:bg-red-50 hover:text-red-700 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-600 dark:bg-slate-700/70 dark:text-slate-200 dark:hover:border-red-700 dark:hover:bg-red-900/40 dark:hover:text-red-200">
              {signingOut ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <LogOut className="h-4 w-4" aria-hidden="true" />}
              <span>{signingOut ? 'Signing out…' : 'Sign out'}</span>
            </button>
            {themeToggle}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-7 sm:px-6 lg:px-8">
        <p className="text-sm text-slate-500 dark:text-slate-400">{profile.role === 'viewer' ? 'Viewer access · Read-only analytics' : profile.role === 'analyst' ? 'Analyst access · Upload and explore datasets' : 'Admin access · Manage roles and datasets'}</p>
        <DatasetUpload canUpload={profile.role !== 'viewer'} onUploaded={afterUpload} />
        {datasetError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100">{datasetError}</p>}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-700 dark:bg-slate-800">
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h1 className="text-xl font-semibold text-ink dark:text-slate-100">Sales overview</h1>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Explore gross sales revenue across the selected receipt records.</p>
            </div>
            <p className="text-xs text-slate-400 dark:text-slate-500">Active view: {activeDescription}</p>
          </div>
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Dataset
              <select value={datasetId} onChange={(event) => selectDataset(event.target.value)} className="mt-1 block min-w-64 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100">
                {datasets.length ? datasets.map((item) => <option key={item.id} value={item.id}>{item.name}{item.is_synthetic ? ' (sample)' : ''}</option>) : <option value={sampleDatasetId}>Synthetic sample</option>}
              </select>
            </label>
            <button type="button" disabled={!data || loading || reportLoading || filters.dataset_id !== datasetId} onClick={() => void generateReport()} className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800 disabled:opacity-50">{reportLoading ? 'Generating report…' : 'Generate Report'}</button>
          </div>
          {reportError && <p role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100">{reportError}</p>}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1.25fr_auto]">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Start date
              <span className="relative mt-1 block"><CalendarDays className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" /><input type="date" value={filters.start_date} min={filterOptions?.min_date ?? undefined} max={filters.end_date || filterOptions?.max_date || undefined} onChange={(event) => setFilters((current) => ({ ...current, start_date: event.target.value }))} className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-700 outline-none focus:border-accent focus:ring-2 focus:ring-teal-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 dark:focus:ring-teal-900" /></span>
            </label>
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">End date
              <span className="relative mt-1 block"><CalendarDays className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" /><input type="date" value={filters.end_date} min={filters.start_date || filterOptions?.min_date || undefined} max={filterOptions?.max_date ?? undefined} onChange={(event) => setFilters((current) => ({ ...current, end_date: event.target.value }))} className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-700 outline-none focus:border-accent focus:ring-2 focus:ring-teal-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 dark:focus:ring-teal-900" /></span>
            </label>
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Category
              <select value={filters.category} onChange={(event) => setFilters((current) => ({ ...current, category: event.target.value }))} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-accent focus:ring-2 focus:ring-teal-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100 dark:focus:ring-teal-900">
                <option value="">All categories</option>
                {(filterOptions?.categories ?? []).map((category) => <option key={category} value={category}>{category}</option>)}
              </select>
            </label>
            <button onClick={reset} className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-slate-300 px-4 text-sm font-medium text-slate-700 hover:border-slate-400 hover:bg-slate-50 dark:border-slate-600 dark:text-slate-200 dark:hover:border-slate-500 dark:hover:bg-slate-700"><RotateCcw className="h-4 w-4" /> Reset</button>
          </div>
        </section>

        {dataError && <div role="alert" className="flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100"><AlertCircle className="h-5 w-5 shrink-0" />{dataError}</div>}
        {loading ? <DashboardSkeleton /> : data ? <>

        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Key performance indicators">
          <MetricCard label="Total Revenue" value={inr.format(dashboard.kpis.revenue)} icon={<CircleDollarSign className="h-5 w-5" />} tone="bg-teal-50 text-teal-700 dark:bg-teal-900/50 dark:text-teal-300" />
          <MetricCard label="Total Orders" value={number.format(dashboard.kpis.orders)} icon={<ShoppingCart className="h-5 w-5" />} tone="bg-blue-50 text-blue-700 dark:bg-blue-900/50 dark:text-blue-300" />
          <MetricCard label="Units Sold" value={number.format(dashboard.kpis.units)} icon={<Package className="h-5 w-5" />} tone="bg-violet-50 text-violet-700 dark:bg-violet-900/50 dark:text-violet-300" />
          <MetricCard label="Average Order Value" value={inr.format(dashboard.kpis.average_order_value)} icon={<TrendingUp className="h-5 w-5" />} tone="bg-orange-50 text-orange-700 dark:bg-orange-900/50 dark:text-orange-300" />
        </section>

        {data && <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-700 dark:bg-slate-800"><h2 className="text-base font-semibold text-ink dark:text-slate-100">Key Insights</h2><ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600 dark:text-slate-300">{(data.insights?.items.length ? data.insights.items : ['No insights are available for the selected records.']).map((item) => <li key={item}>{item}</li>)}</ul></section>}

        {empty ? <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center text-sm text-slate-500 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-400">No sales match these filters. Try a wider date range or reset the category.</div> : <>
          <section className="grid gap-6 lg:grid-cols-2">
            <ChartCard title="Monthly revenue trend" description="Gross revenue by calendar month (INR)">
              {dashboard.monthly_revenue.length ? <ResponsiveContainer width="100%" height={280}><LineChart data={dashboard.monthly_revenue} margin={{ top: 8, right: 8, bottom: 8, left: 8 }}><CartesianGrid strokeDasharray="3 3" stroke={chartGrid} /><XAxis dataKey="month" tickFormatter={formatMonth} tick={{ fill: chartMuted, fontSize: 12 }} /><YAxis tickFormatter={(value) => `₹${Number(value) / 1000}k`} tick={{ fill: chartMuted, fontSize: 12 }} width={58} /><Tooltip contentStyle={tooltipStyle} formatter={(value: number) => inr.format(value)} labelFormatter={(label) => formatMonth(String(label))} /><Line type="monotone" dataKey="revenue" stroke={darkMode ? '#2dd4bf' : '#0f766e'} strokeWidth={3} dot={{ r: 4, fill: darkMode ? '#2dd4bf' : '#0f766e' }} /></LineChart></ResponsiveContainer> : <EmptyChart />}
            </ChartCard>
            <ChartCard title="Revenue by category" description="Categories ranked by gross revenue (INR)">
              {dashboard.category_revenue.length ? <ResponsiveContainer width="100%" height={280}><BarChart data={dashboard.category_revenue} layout="vertical" margin={{ top: 8, right: 12, bottom: 8, left: 12 }}><CartesianGrid strokeDasharray="3 3" stroke={chartGrid} horizontal={false} /><XAxis type="number" tickFormatter={(value) => `₹${Number(value) / 1000}k`} tick={{ fill: chartMuted, fontSize: 12 }} /><YAxis type="category" dataKey="category" width={88} tick={{ fill: chartStrong, fontSize: 12 }} /><Tooltip contentStyle={tooltipStyle} formatter={(value: number) => inr.format(value)} /><Bar dataKey="revenue" fill={darkMode ? '#60a5fa' : '#2563eb'} radius={[0, 5, 5, 0]} /></BarChart></ResponsiveContainer> : <EmptyChart />}
            </ChartCard>
          </section>
          <ChartCard title="Top 5 products by revenue" description="Highest gross revenue products within the active filters">
            {dashboard.top_products.length ? <ResponsiveContainer width="100%" height={280}><BarChart data={dashboard.top_products} margin={{ top: 8, right: 12, bottom: 35, left: 8 }}><CartesianGrid strokeDasharray="3 3" stroke={chartGrid} vertical={false} /><XAxis dataKey="product_name" angle={-18} textAnchor="end" interval={0} tick={{ fill: chartStrong, fontSize: 11 }} /><YAxis tickFormatter={(value) => `₹${Number(value) / 1000}k`} tick={{ fill: chartMuted, fontSize: 12 }} width={58} /><Tooltip contentStyle={tooltipStyle} formatter={(value: number) => inr.format(value)} /><Bar dataKey="revenue" radius={[5, 5, 0, 0]}>{dashboard.top_products.map((product, index) => <Cell key={product.product_name} fill={chartColors[index % chartColors.length]} />)}</Bar></BarChart></ResponsiveContainer> : <EmptyChart />}
          </ChartCard>
        </>}

        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-700 dark:bg-slate-800">
          <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-5 py-4 dark:border-slate-700"><div><h2 className="text-base font-semibold text-ink dark:text-slate-100">Recent sales</h2><p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Latest 20 matching receipts, newest first.</p></div><span className="text-xs text-slate-400 dark:text-slate-500">{dashboard.recent_sales.length} shown</span></div>
          {dashboard.recent_sales.length ? <div className="overflow-x-auto"><table className="min-w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-900 dark:text-slate-400"><tr><th className="px-5 py-3 font-medium">Date</th><th className="px-5 py-3 font-medium">Product</th><th className="px-5 py-3 font-medium">Category</th><th className="px-5 py-3 text-right font-medium">Qty</th><th className="px-5 py-3 text-right font-medium">Unit price</th><th className="px-5 py-3 text-right font-medium">Line revenue</th></tr></thead><tbody className="divide-y divide-slate-100 dark:divide-slate-700">{dashboard.recent_sales.map((sale) => <tr key={sale.receipt_id} className="hover:bg-slate-50 dark:hover:bg-slate-700/50"><td className="whitespace-nowrap px-5 py-3 text-slate-600 dark:text-slate-300">{sale.sale_date}</td><td className="whitespace-nowrap px-5 py-3 font-medium text-ink dark:text-slate-100">{sale.product_name}</td><td className="whitespace-nowrap px-5 py-3 text-slate-600 dark:text-slate-300">{sale.category}</td><td className="px-5 py-3 text-right text-slate-600 dark:text-slate-300">{number.format(sale.quantity)}</td><td className="whitespace-nowrap px-5 py-3 text-right text-slate-600 dark:text-slate-300">{inr.format(sale.unit_price)}</td><td className="whitespace-nowrap px-5 py-3 text-right font-medium text-ink dark:text-slate-100">{inr.format(sale.revenue)}</td></tr>)}</tbody></table></div> : <div className="px-5 py-12 text-center text-sm text-slate-500 dark:text-slate-400">No matching sales to display.</div>}
        </section>
        </> : null}
        <footer className="pb-4 text-center text-xs text-slate-400 dark:text-slate-500">{synthetic ? 'RetailLens uses synthetic retail data for demonstration.' : 'RetailLens displays the selected uploaded dataset.'} Revenue is gross sales, not profit.</footer>
      </main>
      {adminOpen && profile.role === 'admin' && <AdminUsersModal currentId={profile.id} close={() => setAdminOpen(false)} />}
    </div>
    {signingOut && <SignOutOverlay />}
    </>
  )
}

