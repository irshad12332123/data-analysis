import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { getAdminUsers, updateUserRole } from '../api/client'
import type { UserProfile, UserRole } from '../api/types'
import { UsersSkeleton } from './Skeletons'

export function AdminUsersModal({ currentId, close }: { currentId: string; close: () => void }) {
  const [users, setUsers] = useState<UserProfile[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    void getAdminUsers(controller.signal).then(result => setUsers(result.users))
      .catch((cause: Error) => { if (cause.name !== 'AbortError') setError(cause.message) })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [])
  useEffect(() => {
    const handler = (event: KeyboardEvent) => { if (event.key === 'Escape') close() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [close])
  const change = async (user: UserProfile, role: UserRole) => {
    setSaving(user.id); setError(''); setNotice('')
    try {
      const updated = await updateUserRole(user.id, role)
      setUsers(current => current.map(item => item.id === updated.id ? updated : item))
      setNotice(`${updated.email} is now ${updated.role}.`)
    } catch (cause) { setError((cause as Error).message) }
    finally { setSaving('') }
  }
  return <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm" onMouseDown={event => { if (event.target === event.currentTarget) close() }}>
    <section role="dialog" aria-modal="true" aria-labelledby="roles-title" className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white p-5 shadow-xl dark:bg-slate-800">
      <div className="mb-4 flex justify-between"><div><h2 id="roles-title" className="text-lg font-semibold dark:text-slate-100">Manage roles</h2><p className="text-sm text-slate-500 dark:text-slate-400">Assign access to registered users.</p></div><button onClick={close} aria-label="Close role manager"><X className="h-5 w-5" /></button></div>
      {error && <p role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100">{error}</p>}
      {notice && <p role="status" className="mb-3 text-sm text-teal-700 dark:text-teal-200">{notice}</p>}
      {loading ? <UsersSkeleton /> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b dark:border-slate-700"><th className="p-2">Email</th><th className="p-2">Name</th><th className="p-2">Role</th><th className="p-2">Change role</th></tr></thead><tbody>{users.map(user => <tr key={user.id} className="border-b dark:border-slate-700"><td className="p-2">{user.email}{user.id === currentId ? ' (you)' : ''}</td><td className="p-2">{user.full_name || '—'}</td><td className="p-2 capitalize">{user.role}</td><td className="p-2"><select aria-label={`Role for ${user.email}`} title={user.id === currentId ? 'You cannot change your own role' : undefined} value={user.role} disabled={saving === user.id || user.id === currentId} onChange={event => void change(user, event.target.value as UserRole)} className="rounded-lg border border-slate-300 bg-white px-2 py-1 disabled:opacity-60 dark:border-slate-600 dark:bg-slate-900">{(['viewer', 'analyst', 'admin'] as const).map(role => <option key={role} value={role} disabled={user.id === currentId && role !== 'admin'}>{role}</option>)}</select></td></tr>)}</tbody></table></div>}
    </section>
  </div>
}
