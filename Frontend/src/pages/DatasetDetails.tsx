import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Database, FileDown, GitBranch } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import {
  getDataset, getDatasetLineage, listDatasetExports,
  type Dataset, type DatasetLineage, type ExportRecord,
} from '../services/dataService'

function Detail({ label, value }: { label: string; value: string | number | null | undefined }) {
  return <div><dt className="text-xs text-muted">{label}</dt><dd className="mt-1 break-words text-sm">{value ?? '—'}</dd></div>
}

export default function DatasetDetails() {
  const { datasetId } = useParams<{ datasetId: string }>()
  const id = Number(datasetId)
  const [dataset, setDataset] = useState<Dataset | null>(null)
  const [lineage, setLineage] = useState<DatasetLineage[]>([])
  const [exports, setExports] = useState<ExportRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    if (!Number.isInteger(id) || id < 1) {
      setError('Invalid dataset ID.')
      setLoading(false)
      return
    }
    try {
      setError('')
      const [datasetData, lineageData, exportData] = await Promise.all([
        getDataset(id),
        getDatasetLineage(id),
        listDatasetExports(id),
      ])
      setDataset(datasetData)
      setLineage(lineageData)
      setExports(exportData)
    } catch {
      setError('Unable to load this dataset. Check your access and try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [id])

  if (loading) return <p className="py-8 text-center text-sm text-muted">Loading dataset details…</p>
  if (error || !dataset) return <div>
    <Link to="/datasets" className="mb-4 inline-flex items-center gap-2 text-sm underline"><ArrowLeft className="size-4" />Back to datasets</Link>
    <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error || 'Dataset not found.'}<button onClick={() => { setLoading(true); void load() }} className="ml-2 underline">Retry</button></div>
  </div>

  return <>
    <Link to="/datasets" className="mb-4 inline-flex items-center gap-2 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" />Back to datasets</Link>
    <PageHeader
      title={dataset.name}
      description={`${dataset.dataset_code ?? `Dataset #${dataset.id}`} · ${dataset.domain}`}
      action={<Link to="/quality" className="rounded border border-line px-3 py-2 text-sm">Quality reports</Link>}
    />
    <section className="mb-6 rounded-md border border-line bg-surface p-5">
      <div className="mb-4 flex items-center gap-2"><Database className="size-4 text-muted" /><h2 className="font-semibold">Dataset metadata</h2></div>
      <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Detail label="Record count" value={dataset.record_count.toLocaleString()} />
        <Detail label="Domain" value={dataset.domain} />
        <Detail label="Source type" value={dataset.source_type.replace('_', ' ')} />
        <Detail label="Quality status" value={dataset.quality_status} />
        <Detail label="Pipeline stage" value={dataset.stage} />
        <Detail label="File format" value={dataset.file_format.toUpperCase()} />
        <Detail label="Project ID" value={dataset.project_id} />
        <Detail label="Request ID" value={dataset.request_id ?? '—'} />
        <Detail label="Schema version" value={dataset.schema_version} />
        <Detail label="Created" value={new Date(dataset.created_at).toLocaleString()} />
        <Detail label="Storage location" value={dataset.storage_uri} />
      </dl>
      <div className="mt-5 border-t border-line pt-4">
        <h3 className="mb-2 text-sm font-medium">Features</h3>
        {dataset.features.length ? <div className="flex flex-wrap gap-2">{dataset.features.map((feature, index) => <span key={index} className="rounded bg-canvas px-2 py-1 text-xs">{String(feature)}</span>)}</div> : <p className="text-sm text-muted">No feature metadata recorded.</p>}
      </div>
    </section>

    <section className="mb-6">
      <div className="mb-3 flex items-center gap-2"><GitBranch className="size-4 text-muted" /><h2 className="font-semibold">Data provenance and lineage</h2></div>
      {lineage.length === 0 ? <div className="rounded-md border border-line bg-surface p-5 text-sm text-muted">No lineage records are available for this dataset.</div>
        : <div className="space-y-3">{lineage.map(item => <article key={item.id} className="rounded-md border border-line bg-surface p-4">
          <div className="flex flex-wrap items-center justify-between gap-2"><span className="font-medium capitalize">{item.source_type} data</span><span className="text-xs text-muted">Lineage #{item.id}</span></div>
          <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
            <Detail label="Record partition" value={item.record_ref} />
            <Detail label="Generation method" value={item.generation_method} />
            <Detail label="Original source ID" value={item.original_source_id} />
            <Detail label="Recorded" value={new Date(item.created_at).toLocaleString()} />
          </dl>
          <p className="mt-3 text-xs text-muted">Transformations: {item.transformation_history.length ? item.transformation_history.join(' → ') : 'None recorded'}</p>
        </article>)}</div>}
    </section>

    <section>
      <div className="mb-3 flex items-center gap-2"><FileDown className="size-4 text-muted" /><h2 className="font-semibold">Export history</h2></div>
      {exports.length === 0 ? <div className="rounded-md border border-line bg-surface p-5 text-sm text-muted">No export records exist for this dataset.</div>
        : <div className="overflow-hidden rounded-md border border-line bg-surface divide-y divide-line">
          {exports.map(item => <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div><p className="text-sm font-medium">{item.file_format.toUpperCase()} · Export #{item.id}</p><p className="mt-1 text-xs text-muted">{item.export_location?.startsWith('mock://') ? 'Mock export record — no downloadable file has been created.' : item.export_location ?? 'No file location recorded.'}</p></div>
            <span className="rounded bg-canvas px-2 py-1 text-xs capitalize">{item.status}</span>
          </div>)}
        </div>}
    </section>
  </>
}
