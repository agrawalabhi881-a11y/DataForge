import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Search } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { listDatasets, type Dataset } from '../services/dataService'
import { getProjects, type Project } from '../services/projectService'

const controlClass = 'h-10 rounded border border-line bg-surface px-3 text-sm'

export default function Datasets() {
  const [searchParams] = useSearchParams()
  const [items, setItems] = useState<Dataset[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [query, setQuery] = useState(() => searchParams.get('search') ?? '')
  const [domain, setDomain] = useState('all')
  const [status, setStatus] = useState('all')
  const [sourceType, setSourceType] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    try {
      setError('')
      const [datasets, projectList] = await Promise.all([listDatasets(), getProjects()])
      setItems(datasets)
      setProjects(projectList)
    } catch {
      setError('Unable to load datasets. Please retry.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [])
  useEffect(() => { setQuery(searchParams.get('search') ?? '') }, [searchParams])

  const projectNames = useMemo(
    () => new Map(projects.map(project => [project.id, project.name])),
    [projects],
  )
  const domains = useMemo(() => [...new Set(items.map(item => item.domain))].sort(), [items])
  const statuses = useMemo(() => [...new Set(items.map(item => item.quality_status))].sort(), [items])
  const sourceTypes = useMemo(() => [...new Set(items.map(item => item.source_type))].sort(), [items])

  const visible = useMemo(() => {
    const term = query.trim().toLowerCase()
    return items.filter(item => {
      const searchable = [
        item.name,
        item.domain,
        item.dataset_code ?? '',
        item.quality_status,
        item.source_type,
        projectNames.get(item.project_id) ?? '',
      ].join(' ').toLowerCase()

      return (!term || searchable.includes(term))
        && (domain === 'all' || item.domain === domain)
        && (status === 'all' || item.quality_status === status)
        && (sourceType === 'all' || item.source_type === sourceType)
    })
  }, [items, query, domain, status, sourceType, projectNames])

  const hasFilters = query.trim() !== '' || domain !== 'all' || status !== 'all' || sourceType !== 'all'

  function clearFilters() {
    setQuery('')
    setDomain('all')
    setStatus('all')
    setSourceType('all')
  }

  return <>
    <PageHeader title="Datasets" description="Browse datasets stored in your DataForge workspace." />
    <div className="mb-4 space-y-3 rounded-md border border-line bg-surface p-3">
      <div className="flex h-10 items-center gap-2 rounded border border-line bg-canvas px-3">
        <Search className="size-4 shrink-0 text-muted" />
        <input
          value={query}
          onChange={event => setQuery(event.target.value)}
          placeholder="Search name, code, domain, project, status, or source type"
          aria-label="Search datasets"
          className="h-full min-w-0 flex-1 bg-transparent text-sm outline-none"
        />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <select aria-label="Filter by domain" value={domain} onChange={event => setDomain(event.target.value)} className={controlClass}>
          <option value="all">All domains</option>
          {domains.map(value => <option key={value} value={value}>{value.replace(/_/g, ' ')}</option>)}
        </select>
        <select aria-label="Filter by quality status" value={status} onChange={event => setStatus(event.target.value)} className={controlClass}>
          <option value="all">All statuses</option>
          {statuses.map(value => <option key={value} value={value}>{value.replace(/_/g, ' ')}</option>)}
        </select>
        <select aria-label="Filter by source type" value={sourceType} onChange={event => setSourceType(event.target.value)} className={controlClass}>
          <option value="all">All source types</option>
          {sourceTypes.map(value => <option key={value} value={value}>{value.replace(/_/g, ' ')}</option>)}
        </select>
        {hasFilters && <button type="button" onClick={clearFilters} className="h-10 px-2 text-sm text-muted underline">Clear filters</button>}
        <span className="ml-auto text-xs text-muted">{loading ? 'Loading…' : `${visible.length} of ${items.length} datasets`}</span>
      </div>
    </div>
    {loading ? <p className="py-8 text-center text-sm text-muted">Loading datasets...</p>
      : error ? <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error}<button onClick={() => { setLoading(true); void load() }} className="ml-2 underline">Retry</button></div>
      : visible.length === 0 ? <div className="rounded-md border border-line bg-surface p-10 text-center"><h2 className="font-semibold">{items.length === 0 ? 'No datasets yet' : 'No matching datasets'}</h2><p className="mt-2 text-sm text-muted">{items.length === 0 ? 'Datasets created by completed requests will appear here.' : 'Try a different search term or clear one or more filters.'}</p>{hasFilters && <button type="button" onClick={clearFilters} className="mt-3 text-sm underline">Clear search and filters</button>}</div>
      : <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{visible.map(dataset => <article key={dataset.id} className="rounded-md border border-line bg-surface p-5">
        <div className="flex items-start justify-between"><span className="font-mono text-xs text-muted">{dataset.dataset_code ?? `Dataset #${dataset.id}`}</span><span className="rounded bg-canvas px-2 py-1 text-xs">{dataset.quality_status}</span></div>
        <h2 className="mt-4 font-semibold"><Link to={`/datasets/${dataset.id}`} className="hover:underline">{dataset.name}</Link></h2>
        <p className="mt-1 text-sm text-muted">{dataset.domain}</p>
        <p className="mt-1 text-xs text-muted">Project: {projectNames.get(dataset.project_id) ?? `#${dataset.project_id}`}</p>
        <dl className="mt-5 grid grid-cols-2 gap-3 border-t border-line pt-4 text-sm">
          <div><dt className="text-xs text-muted">Records</dt><dd className="mt-1 font-mono">{dataset.record_count.toLocaleString()}</dd></div>
          <div><dt className="text-xs text-muted">Source type</dt><dd className="mt-1 capitalize">{dataset.source_type.replace('_', ' ')}</dd></div>
          <div><dt className="text-xs text-muted">Format</dt><dd className="mt-1 uppercase">{dataset.file_format}</dd></div>
          <div><dt className="text-xs text-muted">Created</dt><dd className="mt-1">{new Date(dataset.created_at).toLocaleDateString()}</dd></div>
        </dl>
      </article>)}</div>}
  </>
}
