import { ShieldCheck } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import type { QualityReport } from '../types'

const reports: QualityReport[] = [
  { id:'QR-221', datasetName:'Phishing URLs — v2', completeness:96, validity:94, uniqueness:91, consistency:97, score:94 },
  { id:'QR-218', datasetName:'Lateral Movement Events', completeness:99, validity:98, uniqueness:89, consistency:96, score:96 },
  { id:'QR-205', datasetName:'Secure Code Baseline', completeness:82, validity:88, uniqueness:93, consistency:84, score:87 },
]

function Metric({label,value}:{label:string,value:number}) { return <div><div className="mb-1 flex justify-between text-xs"><span className="text-muted">{label}</span><span className="font-mono">{value}%</span></div><div className="h-1.5 rounded-full bg-line"><div className="h-full rounded-full bg-emerald" style={{width:`${value}%`}} /></div></div> }

export default function Quality() {
  return <><PageHeader title="Quality Reports" description="Review completeness, validity, uniqueness, consistency, and overall readiness." />
    <div className="grid gap-4 lg:grid-cols-2 xl:grid-cols-3">{reports.map(report => <article key={report.id} className="rounded-md border border-line bg-surface p-5">
      <div className="flex items-start justify-between"><div className="grid size-9 place-items-center rounded bg-canvas"><ShieldCheck className="size-5 text-emerald" /></div><div className="text-right"><div className="font-mono text-2xl font-semibold">{report.score}</div><div className="text-xs text-muted">quality score</div></div></div>
      <h2 className="mt-4 font-semibold">{report.datasetName}</h2><p className="mt-1 font-mono text-xs text-muted">{report.id}</p>
      <div className="mt-5 space-y-3"><Metric label="Completeness" value={report.completeness}/><Metric label="Validity" value={report.validity}/><Metric label="Uniqueness" value={report.uniqueness}/><Metric label="Consistency" value={report.consistency}/></div>
    </article>)}</div>
  </>
}
