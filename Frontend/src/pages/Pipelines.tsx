import { useEffect, useState } from 'react'
import { Activity } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import StatusBadge from '../components/common/StatusBadge'
import { listRequests, getRequestStages, type DatasetRequest, type PipelineStage } from '../services/dataService'

type PipelineItem = { request: DatasetRequest; stages: PipelineStage[] }
export default function Pipelines() {
  const [items, setItems] = useState<PipelineItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  async function load() {
    try {
      setError('')
      const requests = await listRequests()
      const rows = await Promise.all(requests.map(async request => ({
        request, stages: await getRequestStages(request.id),
      })))
      setItems(rows)
    } catch { setError('Unable to load pipeline requests and stages.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])
  return <>
    <PageHeader title="Pipeline Monitoring" description="Track the stages recorded for your dataset requests." action={<button onClick={() => {setLoading(true); void load()}} className="rounded border border-line px-3 py-2 text-sm">Refresh</button>} />
    {loading ? <p className="py-8 text-center text-sm text-muted">Loading pipeline activity...</p>
      : error ? <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error}<button onClick={() => {setLoading(true); void load()}} className="ml-2 underline">Retry</button></div>
      : items.length === 0 ? <div className="rounded-md border border-line bg-surface p-10 text-center"><h2 className="font-semibold">No pipeline requests</h2><p className="mt-2 text-sm text-muted">Create a dataset request to see its pipeline stages here.</p></div>
      : <div className="space-y-3">{items.map(({request, stages}) => <article key={request.id} className="rounded-md border border-line bg-surface p-4">
        <div className="flex flex-wrap items-start justify-between gap-3"><div className="flex gap-3"><div className="grid size-9 place-items-center rounded bg-canvas"><Activity className="size-4 text-muted" /></div><div><h2 className="text-sm font-semibold">Request #{request.id} · {request.domain}</h2><p className="mt-1 text-sm text-muted">{request.record_count.toLocaleString()} records · {request.requirements}</p></div></div><StatusBadge status={request.status} /></div>
        <div className="mt-4 border-t border-line pt-3">{stages.length === 0 ? <p className="text-xs text-muted">No stages recorded yet.</p> : <ol className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{stages.map(stage => <li key={stage.id} className="rounded bg-canvas p-3"><div className="flex items-center justify-between gap-2"><span className="text-sm font-medium">{stage.stage.replaceAll('_',' ')}</span><StatusBadge status={stage.status} /></div>{stage.message && <p className="mt-1 text-xs text-muted">{stage.message}</p>}</li>)}</ol>}</div>
      </article>)}</div>}
  </>
}
