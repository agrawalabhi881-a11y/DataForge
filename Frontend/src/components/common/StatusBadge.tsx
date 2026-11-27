import type { JobStatus } from '../../types'
const s: Record<JobStatus, string> = {
  completed: 'bg-emerald/10 text-emerald', running: 'bg-lime/40 text-ink',
  pending: 'bg-line text-muted', failed: 'bg-danger/10 text-danger' }
export default function StatusBadge({ status }: { status: JobStatus }) {
  return <span className={`inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-xs font-medium capitalize ${s[status]}`}>
    <span className={`size-1.5 rounded-full bg-current ${status === 'running' ? 'animate-pulse' : ''}`} />{status}</span>
}
