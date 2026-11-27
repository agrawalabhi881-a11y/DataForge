
import { useEffect, useState } from 'react'
import { FolderKanban, Plus } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import StatusBadge from '../components/common/StatusBadge'
import {
  getProjects,
  createProject,
  type Project,
} from '../services/projectService'

export default function Projects() {
  const [projects, setProjects] = useState<Project[]>([])
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [adding, setAdding] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function loadProjects() {
    try {
      setError(null)
      const data = await getProjects()
      setProjects(data)
    } catch {
      setError('Unable to load projects. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadProjects()
  }, [])

  async function addProject() {
    if (!name.trim() || saving) return

    try {
      setSaving(true)
      setError(null)

      const project = await createProject({
        name: name.trim(),
        description: description.trim() || null,
      })

      setProjects(items => [project, ...items])
      setName('')
      setDescription('')
      setAdding(false)
    } catch {
      setError('Unable to create project. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <PageHeader
        title="Projects"
        description="Organize dataset creation workspaces and track their outputs."
        action={
          <button
            onClick={() => setAdding(true)}
            className="flex h-9 items-center gap-2 rounded bg-ink px-3 text-sm font-medium text-white"
          >
            <Plus className="size-4" />
            New project
          </button>
        }
      />

      {adding && (
        <div className="mb-4 flex flex-col gap-2 rounded-md border border-line bg-surface p-3">
          <input
            autoFocus
            value={name}
            onChange={e => setName(e.target.value)}
            placeholder="Project name"
            maxLength={150}
            className="h-9 rounded border border-line bg-canvas px-3 text-sm"
          />

          <textarea
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="Project description (optional)"
            maxLength={2000}
            className="min-h-20 rounded border border-line bg-canvas px-3 py-2 text-sm"
          />

          <div className="flex gap-2">
            <button
              onClick={() => void addProject()}
              disabled={!name.trim() || saving}
              className="rounded bg-emerald px-3 py-2 text-sm text-white disabled:opacity-50"
            >
              {saving ? 'Creating...' : 'Create'}
            </button>

            <button
              onClick={() => {
                setAdding(false)
                setName('')
                setDescription('')
              }}
              className="px-2 text-sm text-muted"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {error && (
        <div className="mb-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-700">
          {error}
          <button
            onClick={() => void loadProjects()}
            className="ml-2 underline"
          >
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <p className="py-8 text-center text-sm text-muted">
          Loading projects...
        </p>
      ) : projects.length === 0 ? (
        <div className="rounded-md border border-line bg-surface p-10 text-center">
          <FolderKanban className="mx-auto size-8 text-muted" />
          <h2 className="mt-3 font-semibold">No projects yet</h2>
          <p className="mt-1 text-sm text-muted">
            Create your first DataForge project.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {projects.map(project => (
            <article
              key={project.id}
              className="rounded-md border border-line bg-surface p-5"
            >
              <div className="flex items-start justify-between">
                <div className="grid size-9 place-items-center rounded bg-canvas">
                  <FolderKanban className="size-5 text-muted" />
                </div>
                <StatusBadge status={project.status} />
              </div>

              <h2 className="mt-5 font-semibold">{project.name}</h2>

              <p className="mt-1 min-h-10 text-sm text-muted">
                {project.description || 'No description provided.'}
              </p>

              <div className="mt-5 border-t border-line pt-3 text-xs text-muted">
                Created {new Date(project.created_at).toLocaleString()}
              </div>
            </article>
          ))}
        </div>
      )}
    </>
  )
}
