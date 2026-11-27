export default function StatCard({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return <div className="border-l-2 border-ink/80 pl-4">
    <div className="text-xs uppercase tracking-wider text-muted">{label}</div>
    <div className="mt-1 font-mono text-3xl font-medium tabular-nums">{value}</div>
    {hint && <div className="text-xs text-muted">{hint}</div>}</div>
}
