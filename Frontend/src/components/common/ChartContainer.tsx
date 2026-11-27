import type { ReactNode } from 'react'
export default function ChartContainer({ title, children, className = '' }: { title: string; children: ReactNode; className?: string }) {
  return <section className={`rounded-md border border-line bg-surface p-4 ${className}`}>
    <h2 className="mb-3 text-sm font-medium">{title}</h2><div className="h-56">{children}</div></section>
}
