import { useEffect, useState } from 'react'
import { BarChart3, GitCompareArrows, SearchCheck } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { listDatasets, getDatasetProfile, compareDatasets, type Dataset, type DatasetProfile, type DatasetComparison } from '../services/dataService'

export default function DatasetIntelligence() {
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [selected, setSelected] = useState('')
  const [profile, setProfile] = useState<DatasetProfile | null>(null)
  const [left, setLeft] = useState('')
  const [right, setRight] = useState('')
  const [comparison, setComparison] = useState<DatasetComparison | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function load() {
    try { const rows = await listDatasets(); setDatasets(rows); if (rows.length) { setSelected(String(rows[0].id)); setLeft(String(rows[0].id)); if (rows.length > 1) setRight(String(rows[1].id)) } }
    catch { setError('Unable to load your datasets.') } finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])
  async function runProfile() {
    if (!selected) return
    setBusy(true); setError('')
    try { setProfile(await getDatasetProfile(Number(selected))) } catch { setError('Could not profile this dataset. Check that its persisted file is available and is within the profiling limit.') } finally { setBusy(false) }
  }
  async function runCompare() {
    if (!left || !right || left === right) { setError('Select two different datasets to compare.'); return }
    setBusy(true); setError('')
    try { setComparison(await compareDatasets(Number(left), Number(right))) } catch { setError('Could not compare these datasets. Check that both persisted files are available.') } finally { setBusy(false) }
  }
  const card = 'rounded-md border border-line bg-surface p-4'
  return <>
    <PageHeader title="Dataset Intelligence" description="Profile actual stored records, inspect validation findings, and compare dataset versions." />
    {loading ? <p className="py-8 text-center text-sm text-muted">Loading datasets...</p> : <>
      {error && <div role="alert" className="mb-4 rounded border border-danger/30 p-3 text-sm">{error}</div>}
      <section className="mb-6">
        <div className="mb-3 flex items-center gap-2"><SearchCheck className="size-5 text-emerald" /><h2 className="font-semibold">Dataset profiler and validation</h2></div>
        <div className="flex flex-wrap gap-2"><select className="min-w-64 rounded border border-line bg-surface px-3 py-2 text-sm" value={selected} onChange={e => { setSelected(e.target.value); setProfile(null) }}><option value="">Choose dataset</option>{datasets.map(d => <option key={d.id} value={d.id}>{d.name} · {d.dataset_code ?? d.id}</option>)}</select><button disabled={!selected || busy} onClick={() => void runProfile()} className="rounded bg-emerald px-4 py-2 text-sm font-medium text-white disabled:opacity-50">{busy ? 'Analyzing…' : 'Analyze dataset'}</button></div>
        {profile && <div className="mt-4 space-y-4">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><div className={card}><p className="text-xs text-muted">Records profiled</p><p className="mt-1 text-2xl font-semibold">{profile.record_count.toLocaleString()}</p></div><div className={card}><p className="text-xs text-muted">Columns</p><p className="mt-1 text-2xl font-semibold">{profile.column_count}</p></div><div className={card}><p className="text-xs text-muted">Duplicate rows</p><p className="mt-1 text-2xl font-semibold">{profile.duplicate_records}</p></div><div className={card}><p className="text-xs text-muted">Missing cells</p><p className="mt-1 text-2xl font-semibold">{profile.validation.missing_cells}</p></div></div>
          {profile.truncated && <p className="text-xs text-muted">Profiling is limited to the first 200,000 rows.</p>}
          <div className={card}><h3 className="mb-3 font-medium">Validation findings</h3><div className="space-y-2">{profile.validation.checks.map(check => <div key={check.name} className="flex flex-wrap items-start justify-between gap-2 border-b border-line pb-2 last:border-0"><div><p className="text-sm font-medium">{check.name}</p><p className="text-xs text-muted">{check.message}</p></div><span className={'rounded px-2 py-1 text-xs ' + (check.status === 'passed' ? 'bg-emerald/10 text-emerald' : check.status === 'failed' ? 'bg-danger/10 text-danger' : 'bg-canvas text-muted')}>{check.status}</span></div>)}</div><ul className="mt-3 list-disc pl-5 text-xs text-muted">{profile.validation.limitations.map(x => <li key={x}>{x}</li>)}</ul></div>
          {Object.keys(profile.label_distribution).length > 0 && <div className={card}><h3 className="mb-3 font-medium">Label distribution</h3><div className="space-y-2">{Object.entries(profile.label_distribution).map(([label,count]) => <div key={label} className="flex items-center gap-3 text-sm"><span className="w-28 truncate">{label}</span><div className="h-2 flex-1 rounded bg-canvas"><div className="h-2 rounded bg-emerald" style={{width: (count / Math.max(1, profile.record_count) * 100) + '%'}} /></div><span className="w-16 text-right font-mono text-xs">{count}</span></div>)}</div></div>}
          <div className={card}><h3 className="mb-3 font-medium">Column profile</h3><div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead><tr className="border-b border-line text-muted"><th className="p-2">Column</th><th className="p-2">Type</th><th className="p-2">Missing</th><th className="p-2">Unique</th><th className="p-2">Statistics / frequent values</th></tr></thead><tbody>{profile.columns.map(col => <tr key={col.name} className="border-b border-line"><td className="p-2 font-medium">{col.name}</td><td className="p-2">{col.dtype}</td><td className="p-2">{col.missing} ({col.missing_percent}%)</td><td className="p-2">{col.unique}</td><td className="max-w-xs p-2">{col.numeric ? JSON.stringify(col.numeric) : (col.top_values ?? []).map(x => x.value + ' (' + x.count + ')').join(', ')}</td></tr>)}</tbody></table></div></div>
          <div className={card}><h3 className="mb-3 font-medium">Record preview (first 25)</h3><pre className="max-h-80 overflow-auto rounded bg-canvas p-3 text-xs">{JSON.stringify(profile.preview, null, 2)}</pre></div>
        </div>}
      </section>
      <section>
        <div className="mb-3 flex items-center gap-2"><GitCompareArrows className="size-5 text-emerald" /><h2 className="font-semibold">Dataset comparison</h2></div>
        <div className="flex flex-wrap gap-2"><select aria-label="First dataset" className="min-w-56 rounded border border-line bg-surface px-3 py-2 text-sm" value={left} onChange={e => setLeft(e.target.value)}><option value="">First dataset</option>{datasets.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}</select><select aria-label="Second dataset" className="min-w-56 rounded border border-line bg-surface px-3 py-2 text-sm" value={right} onChange={e => setRight(e.target.value)}><option value="">Second dataset</option>{datasets.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}</select><button disabled={busy || !left || !right} onClick={() => void runCompare()} className="rounded border border-line px-4 py-2 text-sm disabled:opacity-50">Compare</button></div>
        {comparison && <div className="mt-4 grid gap-4 lg:grid-cols-2"><div className={card}><h3 className="font-medium">Schema differences</h3><p className="mt-2 text-xs">Shared: {comparison.schema.common_columns.join(', ') || 'None'}</p><p className="mt-2 text-xs">Only in first: {comparison.schema.left_only.join(', ') || 'None'}</p><p className="mt-2 text-xs">Only in second: {comparison.schema.right_only.join(', ') || 'None'}</p></div><div className={card}><h3 className="font-medium">Record quality comparison</h3><p className="mt-2 text-xs">{comparison.left.name}: {comparison.quality.left_duplicate_rows} duplicates, {comparison.quality.left_missing_cells} missing cells</p><p className="mt-2 text-xs">{comparison.right.name}: {comparison.quality.right_duplicate_rows} duplicates, {comparison.quality.right_missing_cells} missing cells</p><pre className="mt-3 overflow-auto rounded bg-canvas p-2 text-xs">{JSON.stringify(comparison.labels, null, 2)}</pre></div><p className="text-xs text-muted lg:col-span-2">{comparison.limitations.join(' ')}</p></div>}
      </section>
    </>}
  </>
}
