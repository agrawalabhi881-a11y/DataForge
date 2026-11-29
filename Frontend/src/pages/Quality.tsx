import axios from 'axios'
import { useEffect, useState } from 'react'
import { ShieldCheck } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { listDatasets, getQualityReport, type Dataset, type QualityReport } from '../services/dataService'

type Row = { dataset: Dataset; report: QualityReport | null; reportError: string | null }

function Metric({ label, value }: { label: string; value: number | null }) {
  const score = value === null ? null : Math.round(value * 100)
  return <div>
    <div className="mb-1 flex justify-between text-xs"><span className="text-muted">{label}</span><span className="font-mono">{score === null ? '—' : `${score}%`}</span></div>
    <div className="h-1.5 rounded-full bg-line"><div className="h-full rounded-full bg-emerald" style={{ width: `${score ?? 0}%` }} /></div>
  </div>
}

function reportErrorMessage(error: unknown) {
  if (!axios.isAxiosError(error)) return 'The report could not be loaded.'
  if (!error.response) return 'Network error while loading this report. Check your connection and retry.'
  if (error.response.status === 404) return 'No quality report has been generated for this dataset yet.'
  if (error.response.status === 403) return 'You do not have permission to view this report.'
  if (error.response.status === 401) return 'Your session has expired. Please sign in again.'
  return `The report service returned an error (${error.response.status}). Try again later.`
}

export default function Quality() {
  const [rows, setRows] = useState<Row[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [expandedId, setExpandedId] = useState<number | null>(null)

  async function load() {
    try {
      setError('')
      const datasets = await listDatasets()
      const reports = await Promise.all(datasets.map(async dataset => {
        try {
          return { report: await getQualityReport(dataset.id), reportError: null }
        } catch (reportError) {
          return { report: null, reportError: reportErrorMessage(reportError) }
        }
      }))
      setRows(datasets.map((dataset, index) => ({
        dataset,
        report: reports[index].report,
        reportError: reports[index].reportError,
      })))
    } catch {
      setError('Unable to load datasets for quality reporting. Please retry.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [])

  return <>
    <PageHeader title="Quality Reports" description="Review quality metrics returned by the backend for each dataset." />
    {loading ? <p className="py-8 text-center text-sm text-muted">Loading quality reports...</p>
      : error ? <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error}<button onClick={() => { setLoading(true); void load() }} className="ml-2 underline">Retry</button></div>
      : rows.length === 0 ? <div className="rounded-md border border-line bg-surface p-10 text-center"><h2 className="font-semibold">No quality reports</h2><p className="mt-2 text-sm text-muted">Reports will appear after datasets have been created and assessed.</p></div>
      : <div className="grid gap-4 lg:grid-cols-2 xl:grid-cols-3">{rows.map(({ dataset, report, reportError }) => {
        const isMock = report?.validation_results?.mock === true
        const expanded = expandedId === dataset.id
        return <article key={dataset.id} className="rounded-md border border-line bg-surface p-5">
          <div className="flex items-start justify-between gap-3">
            <div className="grid size-9 place-items-center rounded bg-canvas"><ShieldCheck className="size-5 text-emerald" /></div>
            <span className="rounded bg-canvas px-2 py-1 text-xs">{report ? (isMock ? 'Demo metrics' : 'Report available') : 'Report unavailable'}</span>
          </div>
          <h2 className="mt-4 font-semibold">{dataset.name}</h2>
          <p className="mt-1 text-xs text-muted">{dataset.dataset_code ?? `Dataset #${dataset.id}`}</p>
          {report ? <>
            {isMock && <div role="note" className="mt-4 rounded border border-amber-500/30 bg-amber-500/5 p-3 text-xs text-muted">
              These are demo values from mock pipeline adapters. They are not calculated from the dataset's actual records and must not be treated as verified quality measurements.
            </div>}
            <div className="mt-5 space-y-3">
              <Metric label="Completeness" value={report.completeness_score} />
              <Metric label="Validity" value={report.validity_score} />
              <Metric label="Uniqueness" value={report.uniqueness_score} />
              <Metric label="Consistency" value={report.consistency_score} />
              {report.warnings.length > 0 && <div className="border-t border-line pt-3"><p className="text-xs font-medium">Warnings</p><ul className="mt-1 list-disc pl-4 text-xs text-muted">{report.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul></div>}
            </div>
            <button type="button" onClick={() => setExpandedId(expanded ? null : dataset.id)} aria-expanded={expanded} className="mt-4 border-t border-line pt-3 text-sm underline">
              {expanded ? 'Hide report details' : 'View report details'}
            </button>
            {expanded && <div className="mt-3 space-y-3 border-t border-line pt-3 text-xs">
              <p><span className="text-muted">Report ID:</span> {report.id}</p>
              <p><span className="text-muted">Generated:</span> {new Date(report.created_at).toLocaleString()}</p>
              {report.report_location && <p className="break-all"><span className="text-muted">Report location:</span> {report.report_location}</p>}
              <div><p className="mb-1 font-medium">Class distribution</p><pre className="overflow-x-auto rounded bg-canvas p-2">{JSON.stringify(report.class_distribution, null, 2)}</pre></div>
              <div><p className="mb-1 font-medium">Validation metadata</p><pre className="overflow-x-auto rounded bg-canvas p-2">{JSON.stringify(report.validation_results, null, 2)}</pre></div>
            </div>}
          </> : <p className="mt-5 text-sm text-muted">{reportError ?? 'No report information is available.'}</p>}
        </article>
      })}</div>}
  </>
}
