import { useState } from 'react'
import { FolderKanban, Plus } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import StatusBadge from '../components/common/StatusBadge'
import type { Project } from '../types'

const initialProjects: Project[] = [
  { id: 'p1', name: 'Phishing Detector v2', domain: 'Phishing URLs', description: 'Hybrid URL classification dataset', status: 'running', datasets: 5, updatedAt: '12 min ago' },
  { id: 'p2', name: 'Lateral Movement Corpus', domain: 'Attack Logs', description: 'Multi-stage authentication and network events', status: 'completed', datasets: 4, updatedAt: 'Yesterday' },
  { id: 'p3', name: 'SAST Training Set', domain: 'Vulnerable Code', description: 'Python and Java vulnerability examples', status: 'pending', datasets: 6, updatedAt: '2 days ago' },
]

export default function Projects() {
  const [projects, setProjects] = useState(initialProjects)
  const [name, setName] = useState('')
  const [adding, setAdding] = useState(false)

  const addProject = () => {
    if (!name.trim()) return
    setProjects(items => [{ id: crypto.randomUUID(), name: name.trim(), domain: 'Phishing URLs', description: 'New DataForge project', status: 'pending', datasets: 0, updatedAt: 'Just now' }, ...items])
    setName(''); setAdding(false)
  }

  return <>
    <PageHeader title="Projects" description="Organize dataset creation workspaces and track their outputs." action={<button onClick={() => setAdding(true)} className="flex h-9 items-center gap-2 rounded bg-ink px-3 text-sm font-medium text-white"><Plus className="size-4" />New project</button>} />
    {adding && <div className="mb-4 flex gap-2 rounded-md border border-line bg-surface p-3"><input autoFocus value={name} onChange={e => setName(e.target.value)} onKeyDown={e => e.key === 'Enter' && addProject()} placeholder="Project name" className="h-9 flex-1 rounded border border-line bg-canvas px-3 text-sm" /><button onClick={addProject} className="rounded bg-emerald px-3 text-sm text-white">Create</button><button onClick={() => setAdding(false)} className="px-2 text-sm text-muted">Cancel</button></div>}
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{projects.map(project => <article key={project.id} className="rounded-md border border-line bg-surface p-5">
      <div className="flex items-start justify-between"><div className="grid size-9 place-items-center rounded bg-canvas"><FolderKanban className="size-5 text-muted" /></div><StatusBadge status={project.status} /></div>
      <h2 className="mt-5 font-semibold">{project.name}</h2><p className="mt-1 min-h-10 text-sm text-muted">{project.description}</p>
      <div className="mt-5 flex items-center justify-between border-t border-line pt-3 text-xs text-muted"><span>{project.domain}</span><span>{project.datasets} datasets</span></div>
      <div className="mt-2 text-xs text-muted">Updated {project.updatedAt}</div>
    </article>)}</div>
  </>
}
