import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Menu, Search } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { listDatasets, type Dataset } from '../../services/dataService'
import { getProjects, type Project } from '../../services/projectService'
import UserMenu, { initials } from '../auth/UserMenu'

type SearchResult =
  | { kind: 'dataset'; id: number; label: string; detail: string }
  | { kind: 'project'; id: number; label: string; detail: string }

export default function AppHeader({ onMenu }: { onMenu: () => void }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult[]>([])
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)

  useEffect(() => {
    const term = query.trim().toLowerCase()
    if (term.length < 2) {
      setResults([])
      setSearchError('')
      setSearching(false)
      return
    }

    let cancelled = false
    const timeoutId = window.setTimeout(async () => {
      setSearching(true)
      setSearchError('')
      try {
        const [datasets, projects] = await Promise.all([listDatasets(), getProjects()])
        if (cancelled) return

        const datasetResults: SearchResult[] = datasets
          .filter((dataset: Dataset) => [
            dataset.name, dataset.dataset_code ?? '', dataset.domain,
            dataset.quality_status, dataset.source_type,
          ].join(' ').toLowerCase().includes(term))
          .slice(0, 5)
          .map(dataset => ({
            kind: 'dataset',
            id: dataset.id,
            label: dataset.name,
            detail: `Dataset · ${dataset.dataset_code ?? `#${dataset.id}`} · ${dataset.domain}`,
          }))

        const projectResults: SearchResult[] = projects
          .filter((project: Project) => `${project.name} ${project.description ?? ''} ${project.status}`.toLowerCase().includes(term))
          .slice(0, 5)
          .map(project => ({
            kind: 'project',
            id: project.id,
            label: project.name,
            detail: `Project · ${project.status}`,
          }))

        setResults([...datasetResults, ...projectResults])
      } catch {
        if (!cancelled) setSearchError('Search is temporarily unavailable. Please try again.')
      } finally {
        if (!cancelled) setSearching(false)
      }
    }, 250)

    return () => {
      cancelled = true
      window.clearTimeout(timeoutId)
    }
  }, [query])

  function openResult(result: SearchResult) {
    const path = result.kind === 'dataset' ? '/datasets' : '/projects'
    const search = new URLSearchParams({ search: result.label })
    navigate(`${path}?${search.toString()}`)
    setQuery('')
    setResults([])
    setSearchOpen(false)
  }

  return <header className="flex h-14 items-center gap-3 border-b border-line bg-surface px-4">
    <button onClick={onMenu} className="rounded p-1.5 hover:bg-canvas lg:hidden" aria-label="Open navigation"><Menu className="size-5" /></button>
    <div className="relative max-w-sm flex-1">
      <label className="relative block">
        <span className="sr-only">Search datasets and projects</span>
        <Search className="absolute left-2.5 top-2.5 size-4 text-muted" />
        <input
          value={query}
          onChange={event => setQuery(event.target.value)}
          onFocus={() => setSearchOpen(true)}
          onKeyDown={event => { if (event.key === 'Escape') setSearchOpen(false) }}
          placeholder="Search datasets, projects…"
          aria-label="Search datasets and projects"
          aria-expanded={searchOpen && query.trim().length >= 2}
          aria-controls="global-search-results"
          className="h-9 w-full rounded border border-line bg-canvas pl-8 pr-3 text-sm placeholder:text-muted"
        />
      </label>
      {searchOpen && query.trim().length >= 2 && <div id="global-search-results" role="listbox" className="absolute left-0 right-0 top-11 z-50 max-h-80 overflow-y-auto rounded-md border border-line bg-surface p-1 shadow-lg">
        {searching ? <p className="p-3 text-sm text-muted">Searching…</p>
          : searchError ? <p role="alert" className="p-3 text-sm text-danger">{searchError}</p>
          : results.length === 0 ? <p className="p-3 text-sm text-muted">No matching datasets or projects.</p>
          : results.map(result => <button
            key={`${result.kind}-${result.id}`}
            type="button"
            role="option"
            aria-selected="false"
            onClick={() => openResult(result)}
            className="block w-full rounded px-3 py-2 text-left hover:bg-canvas"
          >
            <span className="block truncate text-sm font-medium">{result.label}</span>
            <span className="block truncate text-xs text-muted">{result.detail}</span>
          </button>)}
      </div>}
    </div>
    {user && <UserMenu trigger={<div className="flex items-center gap-2 rounded p-1 hover:bg-canvas">
      {user.avatarUrl ? <img src={user.avatarUrl} alt="" className="size-8 rounded-full object-cover" /> : <div className="grid size-8 place-items-center rounded-full bg-charcoal text-xs text-white">{initials(user.name)}</div>}
      <div className="hidden text-left sm:block"><div className="max-w-32 truncate text-xs font-medium">{user.name}</div><div className="max-w-32 truncate text-[11px] text-muted">{user.email}</div></div>
    </div>} />}
  </header>
}
