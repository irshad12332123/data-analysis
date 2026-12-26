import type { DashboardResponse, Dataset, FiltersResponse, UploadIssue, UploadSummary, UserProfile, UserRole } from './types'

export class ApiError extends Error {
  constructor(message: string, public status: number, public issues: UploadIssue[] = []) { super(message) }
}

let refreshPromise: Promise<boolean> | null = null

async function refreshAccessSession(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = fetch('/api/auth/refresh', {
      method: 'POST', credentials: 'same-origin', headers: { 'X-Requested-With': 'RetailLens' },
    })
      .then((res) => res.ok)
      .catch(() => false)
      .finally(() => { refreshPromise = null })
  }
  return refreshPromise
}

async function authorizedFetch(url: string, signal?: AbortSignal, init?: RequestInit) {
  const options = { ...init, signal, credentials: 'same-origin' as const,
    headers: { ...init?.headers, ...(init?.method && init.method !== 'GET' ? { 'X-Requested-With': 'RetailLens' } : {}) } }
  let response = await fetch(url, options)
  if (response.status === 401 && url !== '/api/auth/refresh') {
    const refreshed = await refreshAccessSession()
    if (refreshed) response = await fetch(url, options)
    else if (url !== '/api/me') window.dispatchEvent(new Event('retaillens:session-expired'))
  }
  return response
}

async function request<T>(url: string, signal?: AbortSignal, init?: RequestInit): Promise<T> {
  const response = await authorizedFetch(url, signal, init)
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new ApiError(body.error || (response.status === 404 ? 'API route not found. Restart the current Flask backend with npm run dev.' : `Request failed (${response.status})`), response.status, body.issues ?? [])
  }
  return body as T
}

export function getMe() { return request<UserProfile>('/api/me') }
export async function authPost(path: 'login' | 'signup' | 'logout', body: object = {}) {
  const response = await fetch(`/api/auth/${path}`, { method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'RetailLens' }, body: JSON.stringify(body) })
  const result = await response.json().catch(() => ({}))
  if (!response.ok) throw new ApiError(result.error || (response.status === 404 ? 'Auth API not found. Restart the current Flask backend with npm run dev.' : `Authentication failed (${response.status})`), response.status)
  return result as { status: string }
}
export function getAdminUsers(signal?: AbortSignal) { return request<{ users: UserProfile[] }>('/api/admin/users', signal) }
export function updateUserRole(id: string, role: UserRole) {
  return request<UserProfile>(`/api/admin/users/${encodeURIComponent(id)}/role`, undefined,
    { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role }) })
}

export function getDatasets(signal?: AbortSignal) {
  return request<{ datasets: Dataset[] }>('/api/datasets', signal)
}

export function uploadDataset(file: File) {
  const body = new FormData()
  body.append('file', file)
  return request<UploadSummary>('/api/datasets/upload', undefined, { method: 'POST', body })
}

export function getFilters(datasetId: string, signal?: AbortSignal) {
  return request<FiltersResponse>(`/api/filters?dataset_id=${encodeURIComponent(datasetId)}`, signal)
}

export function getDashboard(
  filters: { dataset_id: string; start_date: string; end_date: string; category: string },
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    dataset_id: filters.dataset_id,
  })
  if (filters.start_date) params.set('start_date', filters.start_date)
  if (filters.end_date) params.set('end_date', filters.end_date)
  if (filters.category) params.set('category', filters.category)
  return request<DashboardResponse>(`/api/dashboard?${params.toString()}`, signal)
}

export async function getReport(filters: { dataset_id: string; start_date: string; end_date: string; category: string }): Promise<Blob> {
  const params = new URLSearchParams({ dataset_id: filters.dataset_id })
  if (filters.start_date) params.set('start_date', filters.start_date)
  if (filters.end_date) params.set('end_date', filters.end_date)
  if (filters.category) params.set('category', filters.category)
  const response = await authorizedFetch(`/api/reports/pdf?${params.toString()}`)
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new ApiError(body.error || `Report request failed (${response.status})`, response.status)
  }
  return response.blob()
}

