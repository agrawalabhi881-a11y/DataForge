import type { JobStatus } from '../../types'

type BadgeStatus =
  | JobStatus
  | 'active'
  | 'archived'
  | 'processing'
  | 'cancelled'

export default function StatusBadge({ status }: { status: string }) {
  const styles: Record<BadgeStatus, string> = {
    completed: 'bg-emerald-50 text-emerald-700',
    running: 'bg-blue-50 text-blue-700',
    pending: 'bg-amber-50 text-amber-700',
    failed: 'bg-red-50 text-red-700',
    active: 'bg-emerald-50 text-emerald-700',
    archived: 'bg-gray-100 text-gray-600',
    processing: 'bg-blue-50 text-blue-700',
    cancelled: 'bg-gray-100 text-gray-600',
  }

  const style = styles[status as BadgeStatus] ?? 'bg-gray-100 text-gray-600'

  return (
    <span className={`inline-flex rounded-full px-2 py-1 text-xs font-medium ${style}`}>
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </span>
  )
}
