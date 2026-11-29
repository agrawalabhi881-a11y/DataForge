import { useEffect, useState } from 'react'
import { Search, RefreshCw, ExternalLink } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import {
  getDiscoverySources,
  type DiscoverySource,
  type DiscoveryDomain,
} from '../services/discoveryService'

const domains: { label: string; value: DiscoveryDomain | '' }[] = [
  { label: 'All domains', value: '' },
  { label: 'Phishing URLs', value: 'phishing' },
  { label: 'Attack Logs', value: 'attack_logs' },
  { label: 'Vulnerable Code', value: 'vulnerable_code' },
  { label: 'User Behavior', value: 'user_behavior' },
]

const domainLabels: Record<DiscoveryDomain, string> = {
  phishing: 'Phishing URLs',
  attack_logs: 'Attack Logs',
  vulnerable_code: 'Vulnerable Code',
  user_behavior: 'User Behavior',
}

const licenseLabels: Record<DiscoverySource['license_status'], string> = {
  unverified: 'Unverified',
  verified_open: 'Verified open',
  restricted: 'Restricted',
}

export default function DataDiscovery() {
  const [sources, setSources] = useState<DiscoverySource[]>([])
  const [query, setQuery] = useState('')
  const [domain, setDomain] = useState<DiscoveryDomain | ''>('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true

    const timer = window.setTimeout(async () => {
      try {
        setLoading(true)
        setError(null)

        const data = await getDiscoverySources({
          search: query.trim() || undefined,
          domain: domain || undefined,
          limit: 100,
          offset: 0,
        })

        if (active) setSources(data)
      } catch {
        if (active) {
          setError('Unable to load data sources. Check your connection and try again.')
        }
      } finally {
        if (active) setLoading(false)
      }
    }, 300)

    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [query, domain])

  async function retry() {
    try {
      setLoading(true)
      setError(null)
      const data = await getDiscoverySources({
        search: query.trim() || undefined,
        domain: domain || undefined,
        limit: 100,
        offset: 0,
      })
      setSources(data)
    } catch {
      setError('Unable to load data sources. Check your connection and try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <PageHeader
        title="Data Discovery"
        description="Explore registered real-data sources and review their metadata and access conditions."
      />

      <div className="mb-4 flex flex-col gap-3 sm:flex-row">
        <div className="flex h-10 flex-1 items-center gap-2 rounded border border-line bg-surface px-3">
          <Search className="size-4 shrink-0 text-muted" />
          <input
            value={query}
            onChange={event => setQuery(event.target.value)}
            placeholder="Search sources, platforms, or dataset identifiers"
            className="h-full min-w-0 flex-1 bg-transparent text-sm outline-none"
          />
        </div>

        <select
          value={domain}
          onChange={event => setDomain(event.target.value as DiscoveryDomain | '')}
          className="h-10 rounded border border-line bg-surface px-3 text-sm"
          aria-label="Filter by domain"
        >
          {domains.map(item => (
            <option key={item.label} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
      </div>

      <div className="mb-3 flex items-center justify-between text-sm text-muted">
        <span>
          {loading ? 'Loading sources...' : `${sources.length} source(s) found`}
        </span>
        <button
          onClick={() => void retry()}
          disabled={loading}
          className="flex items-center gap-2 rounded px-2 py-1 hover:bg-canvas disabled:opacity-50"
        >
          <RefreshCw className="size-4" />
          Refresh
        </button>
      </div>

      {error ? (
        <div className="rounded-md border border-red-300 bg-red-50 p-5 text-sm text-red-700">
          <p>{error}</p>
          <button onClick={() => void retry()} className="mt-2 font-medium underline">
            Try again
          </button>
        </div>
      ) : loading ? (
        <div className="rounded-md border border-line bg-surface p-10 text-center text-sm text-muted">
          Loading registered data sources...
        </div>
      ) : sources.length === 0 ? (
        <div className="rounded-md border border-line bg-surface p-10 text-center">
          <h2 className="font-semibold">No registered sources found</h2>
          <p className="mt-2 text-sm text-muted">
            The catalogue is currently empty for this search. Sources will appear here after they are registered.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-md border border-line bg-surface">
          <table className="w-full min-w-[850px] text-left text-sm">
            <thead className="border-b border-line bg-canvas text-xs text-muted">
              <tr>
                <th className="p-3">Dataset / Source</th>
                <th>Domain</th>
                <th>Platform</th>
                <th>Identifier</th>
                <th>Licence status</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {sources.map(source => (
                <tr key={source.id} className="border-b border-line last:border-0">
                  <td className="p-3">
                    <span className="font-medium">{source.name}</span>
                    {source.license_info && (
                      <p className="mt-1 max-w-xs text-xs text-muted">
                        {source.license_info}
                      </p>
                    )}
                  </td>
                  <td>{domainLabels[source.domain]}</td>
                  <td>{source.platform}</td>
                  <td className="font-mono text-xs">
                    {source.dataset_identifier || 'Not provided'}
                  </td>
                  <td>
                    <span className="rounded bg-canvas px-2 py-1 text-xs">
                      {licenseLabels[source.license_status]}
                    </span>
                  </td>
                  <td>
                    <a
                      href={source.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-emerald hover:underline"
                    >
                      Visit <ExternalLink className="size-3" />
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
