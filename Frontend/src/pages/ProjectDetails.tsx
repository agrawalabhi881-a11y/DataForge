import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Database, FolderKanban, ListChecks } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { getProject, type Project } from '../services/projectService'
import { listDatasets, listRequests, type Dataset, type DatasetRequest } from '../services/dataService'

export default function ProjectDetails() {
  const { projectId } = useParams<{ projectId: string }>()
  const id = Number(projectId)
  const [project, setProject] = useState<Project | null>(null)
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [requests, setRequests] = useState<DatasetRequest[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function load() {
    if (!Number.isInteger(id) || id < 1) {
      setError('Invalid project ID.')
      setLoading(false)
      return
    }
    try {
      setError('')
      const [projectData, allDatasets, allRequests] = await Promise.all([
        getProject(id),
        listDatasets(),
        listRequests(),
      ])
      setProject(projectData)
      setDatasets(allDatasets.filter(dataset => dataset.project_id === id))
      setRequests(allRequests.filter(request => request.project_id === id))
    } catch {
      setError('Unable to load this project workspace. Check your access and try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [id])

  if (loading) return <p className="py-8 text-center text-sm text-muted">Loading project workspace…</p>
  if (error || !project) return <div>
    <Link to="/projects" className="mb-4 inline-flex items-center gap-2 text-sm underline"><ArrowLeft className="size-4" />Back to projects</Link>
    <div role="alert" className="rounded border border-danger/30 p-4 text-sm">{error || 'Project not found.'}<button onClick={() => { setLoading(true); void load() }} className="ml-2 underline">Retry</button></div>
  </div>

  return <>
    <Link to="/projects" className="mb-4 inline-flex items-center gap-2 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" />Back to projects</Link>
    <PageHeader
      title={project.name}
      description={project.description || 'Project workspace and generated data overview.'}
      action={<Link to="/create-dataset" className="rounded bg-ink px-3 py-2 text-sm font-medium text-white">New dataset request</Link>}
    />
    <div className="mb-6 grid gap-4 sm:grid-cols-3">
      <div className="rounded-md border border-line bg-surface p-4"><div className="flex items-center gap-2 text-sm text-muted"><FolderKanban className="size-4" />Project status</div><p className="mt-2 font-semibold capitalize">{project.status}</p></div>
      <div className="rounded-md border border-line bg-surface p-4"><div className="flex items-center gap-2 text-sm text-muted"><Database className="size-4" />Datasets</div><p className="mt-2 font-mono text-xl font-semibold">{datasets.length}</p></div>
      <div className="rounded-md border border-line bg-surface p-4"><div className="flex items-center gap-2 text-sm text-muted"><ListChecks className="size-4" />Requests</div><p className="mt-2 font-mono text-xl font-semibold">{requests.length}</p></div>
    </div>

    <section className="mb-6">
      <h2 className="mb-3 font-semibold">Datasets</h2>
      {datasets.length === 0 ? <div className="rounded-md border border-line bg-surface p-6 text-sm text-muted">No datasets have been created in this project yet.</div>
        : <div className="overflow-hidden rounded-md border border-line bg-surface divide-y divide-line">
          {datasets.map(dataset => <div key={dataset.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div><p className="font-medium">{dataset.name}</p><p className="mt-1 text-xs text-muted">{dataset.dataset_code ?? `Dataset #${dataset.id}`} · {dataset.domain} · {dataset.record_count.toLocaleString()} records</p></div>
            <div className="flex items-center gap-2 text-xs"><span className="rounded bg-canvas px-2 py-1">{dataset.quality_status}</span><Link to={`/datasets?search=${encodeURIComponent(dataset.name)}`} className="underline">Find in datasets</Link></div>
          </div>)}
        </div>}
    </section>

    <section>
      <h2 className="mb-3 font-semibold">Dataset requests</h2>
      {requests.length === 0 ? <div className="rounded-md border border-line bg-surface p-6 text-sm text-muted">No dataset requests have been submitted in this project yet.</div>
        : <div className="overflow-hidden rounded-md border border-line bg-surface divide-y divide-line">
          {requests.map(request => <div key={request.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div><p className="font-medium">Request #{request.id}</p><p className="mt-1 max-w-2xl text-xs text-muted">{request.requirements}</p><p className="mt-1 text-xs text-muted">{request.domain} · {request.record_count.toLocaleString()} records</p></div>
            <span className="rounded bg-canvas px-2 py-1 text-xs capitalize">{request.status}</span>
          </div>)}
        </div>}
    </section>
  </>
}
