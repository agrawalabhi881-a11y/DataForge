import { useEffect, useState } from 'react'
import { FileArchive, FileJson, TableProperties } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { listDatasets, listDatasetExports, createDatasetExport, downloadDatasetExport, type Dataset, type ExportRecord } from '../services/dataService'

type Row = { dataset: Dataset; exports: ExportRecord[] }
const formats = ['csv','json','jsonl','parquet','xlsx'] as const
function FormatIcon({format}:{format:string}) {
  const Icon = format === 'json' || format === 'jsonl' ? FileJson : format === 'parquet' ? FileArchive : TableProperties
  return <Icon className="size-4" />
}
export default function Exports() {
  const [rows,setRows] = useState<Row[]>([])
  const [loading,setLoading] = useState(true)
  const [busy,setBusy] = useState<number|null>(null)
  const [error,setError] = useState('')
  async function load() {
    try {
      setError('')
      const datasets = await listDatasets()
      const exportsByDataset = await Promise.all(datasets.map(dataset => listDatasetExports(dataset.id)))
      setRows(datasets.map((dataset,index)=>({dataset,exports:exportsByDataset[index]})))
    } catch { setError('Unable to load exports.') }
    finally { setLoading(false) }
  }
  useEffect(() => {
    void load()
  }, [])
  async function create(datasetId:number,format:typeof formats[number]) {
    try { setBusy(datasetId); await createDatasetExport(datasetId,format); await load() }
    catch { setError('Export could not be created. Only validated datasets can be exported.') }
    finally { setBusy(null) }
  }
  return <>
    <PageHeader title="Exports" description="Create and review export records for validated datasets." />
    {loading ? <p className="py-8 text-center text-sm text-muted">Loading exports...</p>
      : error && rows.length === 0 ? <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error}<button onClick={()=>{setLoading(true);void load()}} className="ml-2 underline">Retry</button></div>
      : rows.length === 0 ? <div className="rounded-md border border-line bg-surface p-10 text-center"><h2 className="font-semibold">No datasets available</h2><p className="mt-2 text-sm text-muted">Create a dataset before requesting an export.</p></div>
      : <div className="space-y-4">{error && <p role="alert" className="text-sm text-danger">{error}</p>}{rows.map(({dataset,exports:items})=><section key={dataset.id} className="overflow-hidden rounded-md border border-line bg-surface">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line p-4"><div><h2 className="font-medium">{dataset.name}</h2><p className="text-xs text-muted">{dataset.dataset_code ?? `Dataset #${dataset.id}`} · {dataset.quality_status}</p></div><div className="flex flex-wrap gap-2">{formats.map(format=><button key={format} disabled={busy===dataset.id || dataset.quality_status!=='validated'} onClick={()=>void create(dataset.id,format)} className="rounded border border-line px-2 py-1.5 text-xs uppercase disabled:opacity-40">{busy===dataset.id?'Working...':format}</button>)}</div></div>
        {items.length===0 ? <p className="p-4 text-sm text-muted">No exports requested for this dataset.</p> : <div className="divide-y divide-line">{items.map(item=><div key={item.id} className="flex flex-wrap items-center justify-between gap-3 p-3 text-sm"><div className="flex items-center gap-2"><FormatIcon format={item.file_format}/><span className="font-medium uppercase">{item.file_format}</span><span className="font-mono text-xs text-muted">Export #{item.id}</span></div><div className="flex items-center gap-3"><span className="text-xs text-muted">{item.status}{item.error_message ? ` · ${item.error_message}` : ''}</span>{item.status === 'completed' && <button onClick={() => void downloadDatasetExport(item.id, item.file_format).catch(() => setError('Download failed. Please try again.'))} className="rounded border border-line px-2 py-1 text-xs">Download</button>}</div></div>)}</div>}
      </section>)}</div>}
  </>
}
