import { useEffect, useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { listDatasets, type Dataset } from '../services/dataService'

export default function Datasets() {
  const [items, setItems] = useState<Dataset[]>([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    try { setError(''); setItems(await listDatasets()) }
    catch { setError('Unable to load datasets. Please retry.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])

  const visible = useMemo(() => items.filter(item =>
    `${item.name} ${item.domain} ${item.dataset_code ?? ''}`.toLowerCase().includes(query.toLowerCase())
  ), [items, query])

  return <>
    <PageHeader title="Datasets" description="Browse datasets stored in your DataForge workspace." />
    <div className="mb-4 flex h-10 items-center gap-2 rounded border border-line bg-surface px-3">
      <Search className="size-4 text-muted" />
      <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search datasets" className="h-full flex-1 bg-transparent text-sm outline-none" />
    </div>
    {loading ? <p className="py-8 text-center text-sm text-muted">Loading datasets...</p>
      : error ? <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error}<button onClick={() => {setLoading(true); void load()}} className="ml-2 underline">Retry</button></div>
      : visible.length === 0 ? <div className="rounded-md border border-line bg-surface p-10 text-center"><h2 className="font-semibold">No datasets found</h2><p className="mt-2 text-sm text-muted">Datasets created by completed requests will appear here.</p></div>
      : <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{visible.map(dataset => <article key={dataset.id} className="rounded-md border border-line bg-surface p-5">
        <div className="flex items-start justify-between"><span className="font-mono text-xs text-muted">{dataset.dataset_code ?? `Dataset #${dataset.id}`}</span><span className="rounded bg-canvas px-2 py-1 text-xs">{dataset.quality_status}</span></div>
        <h2 className="mt-4 font-semibold">{dataset.name}</h2><p className="mt-1 text-sm text-muted">{dataset.domain}</p>
        <dl className="mt-5 grid grid-cols-2 gap-3 border-t border-line pt-4 text-sm">
          <div><dt className="text-xs text-muted">Records</dt><dd className="mt-1 font-mono">{dataset.record_count.toLocaleString()}</dd></div>
          <div><dt className="text-xs text-muted">Source type</dt><dd className="mt-1 capitalize">{dataset.source_type.replace('_',' ')}</dd></div>
          <div><dt className="text-xs text-muted">Format</dt><dd className="mt-1 uppercase">{dataset.file_format}</dd></div>
          <div><dt className="text-xs text-muted">Created</dt><dd className="mt-1">{new Date(dataset.created_at).toLocaleDateString()}</dd></div>
        </dl>
      </article>)}</div>}
  </>
}
