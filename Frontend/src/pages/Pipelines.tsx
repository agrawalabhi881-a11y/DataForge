import { Activity, RotateCcw } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import StatusBadge from '../components/common/StatusBadge'
import type { PipelineJob } from '../types'

const jobs: PipelineJob[] = [
  { id:'JOB-1042', name:'Phishing Detector v2', stage:'Quality assessment', progress:72, status:'running', updatedAt:'Just now' },
  { id:'JOB-1041', name:'Lateral Movement Corpus', stage:'Dataset export', progress:100, status:'completed', updatedAt:'8 min ago' },
  { id:'JOB-1038', name:'SAST Training Set', stage:'Waiting for discovery', progress:18, status:'pending', updatedAt:'32 min ago' },
  { id:'JOB-1035', name:'Behavior Baseline', stage:'Acquisition', progress:44, status:'failed', updatedAt:'1 h ago' },
]

export default function Pipelines() {
  return <>
    <PageHeader title="Pipeline Monitoring" description="Track discovery, acquisition, processing, generation, validation, and export jobs." />
    <div className="space-y-3">{jobs.map(job => <article key={job.id} className="rounded-md border border-line bg-surface p-4">
      <div className="flex items-start justify-between gap-4"><div className="flex gap-3"><div className="grid size-9 shrink-0 place-items-center rounded bg-canvas"><Activity className="size-4 text-muted" /></div><div><div className="flex items-center gap-2"><h2 className="text-sm font-semibold">{job.name}</h2><span className="font-mono text-xs text-muted">{job.id}</span></div><p className="mt-1 text-sm text-muted">{job.stage}</p></div></div><div className="flex items-center gap-3"><StatusBadge status={job.status} />{job.status === 'failed' && <button aria-label="Retry job" className="rounded p-1.5 hover:bg-canvas"><RotateCcw className="size-4" /></button>}</div></div>
      <div className="mt-4"><div className="mb-1 flex justify-between text-xs text-muted"><span>Progress</span><span className="font-mono">{job.progress}%</span></div><div className="h-1.5 overflow-hidden rounded-full bg-line"><div className="h-full rounded-full bg-emerald" style={{ width:`${job.progress}%` }} /></div></div>
      <p className="mt-2 text-xs text-muted">Updated {job.updatedAt}</p>
    </article>)}</div>
  </>
}
