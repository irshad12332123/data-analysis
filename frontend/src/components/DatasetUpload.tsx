import { useRef, useState } from 'react'
import { FileUp } from 'lucide-react'
import { ApiError, uploadDataset } from '../api/client'
import type { UploadIssue, UploadSummary } from '../api/types'

export function DatasetUpload({ onUploaded, canUpload }: { onUploaded: (summary: UploadSummary) => void; canUpload: boolean }) {
  const input = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [pending, setPending] = useState(false)
  const [summary, setSummary] = useState<UploadSummary | null>(null)
  const [error, setError] = useState('')
  const [issues, setIssues] = useState<UploadIssue[]>([])

  const choose = (candidate?: File) => {
    setFile(candidate ?? null)
    setSummary(null); setError(''); setIssues([])
  }

  const upload = async () => {
    if (!file) return
    setPending(true); setError(''); setIssues([])
    try {
      const result = await uploadDataset(file)
      setSummary(result)
      setFile(null)
      if (input.current) input.current.value = ''
      onUploaded(result)
    } catch (cause) {
      setError((cause as Error).message)
      setIssues(cause instanceof ApiError ? cause.issues : [])
    } finally { setPending(false) }
  }

  return <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-700 dark:bg-slate-800">
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div><h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">Dataset upload</h2><p className="mt-1 text-sm text-slate-500 dark:text-slate-400">Each CSV row is one receipt with one product type. Uploads are kept separate from the synthetic sample.</p></div>
      <a href="/sample_sales.csv" download="RetailLens_sample_sales.csv" className="text-sm font-medium text-teal-700 underline dark:text-teal-300">Download sample CSV</a>
    </div>
    {canUpload ? <div onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); choose(event.dataTransfer.files[0]) }} className={`rounded-xl border-2 border-dashed p-6 text-center ${dragging ? 'border-teal-500 bg-teal-50 dark:bg-teal-900/30' : 'border-slate-300 dark:border-slate-600'}`}>
        <FileUp className="mx-auto h-8 w-8 text-teal-700 dark:text-teal-300" />
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">Drag a CSV here, or choose a file</p>
        <input ref={input} type="file" accept=".csv,text/csv" className="sr-only" onChange={(event) => choose(event.target.files?.[0])} aria-label="Choose CSV file" />
        <button type="button" onClick={() => input.current?.click()} className="mt-3 rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 dark:border-slate-600 dark:text-slate-200">Select CSV</button>
    </div> : <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-600 dark:bg-slate-900 dark:text-slate-300">Viewer access is read-only. Analyst or admin access is required to upload.</p>}
      {file && <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm"><p className="text-slate-700 dark:text-slate-200">{file.name} · {(file.size / 1024).toFixed(1)} KB</p><button type="button" disabled={pending} onClick={() => void upload()} className="rounded-lg bg-teal-700 px-4 py-2 font-medium text-white disabled:opacity-50">{pending ? 'Uploading and validating…' : 'Upload dataset'}</button></div>}
    {error && <p role="alert" className="mt-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/40 dark:text-red-100">{error}</p>}
    {summary && <div role="status" className="mt-4 rounded-lg bg-teal-50 p-4 text-sm text-teal-900 dark:bg-teal-900/30 dark:text-teal-100"><p className="font-semibold">Dataset uploaded · Preprocessing summary</p><p className="mt-1">Rows read: {summary.total_rows} · Saved: {summary.valid_rows} · Exact duplicates removed: {summary.duplicates_removed} · Invalid rows rejected: {summary.invalid_rows}</p></div>}
    {(issues.length || summary?.issues.length) ? <div className="mt-3 text-sm text-slate-600 dark:text-slate-300"><p className="font-medium">Validation feedback (first 20 rows)</p><ul className="mt-1 list-disc space-y-1 pl-5">{(issues.length ? issues : summary?.issues ?? []).map((issue) => <li key={issue.row}>Row {issue.row}{issue.receipt_id ? ` (${issue.receipt_id})` : ''}: {issue.reason}</li>)}</ul></div> : null}
  </section>
}
