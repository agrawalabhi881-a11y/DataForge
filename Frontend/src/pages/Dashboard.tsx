import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import PageHeader from '../components/common/PageHeader'
import StatCard from '../components/common/StatCard'
import StatusBadge from '../components/common/StatusBadge'
import ChartContainer from '../components/common/ChartContainer'
import { useDashboard } from '../hooks/useDashboard'
import { useAuth } from '../context/AuthContext'

const SOURCE_COLORS = ['#16181a', '#b6f23c', '#0f9d6b']

export default function Dashboard() {
  const { data, isLoading, isError, refetch } = useDashboard()
  const { user } = useAuth()

  if (isLoading) {
    return (
      <div className="space-y-4" aria-busy="true">
        {[0, 1, 2].map(i => (
          <div key={i} className="h-24 animate-pulse rounded bg-line" />
        ))}
      </div>
    )
  }

  if (isError || !data) {
    return (
      <div role="alert" className="rounded border border-danger/30 bg-danger/5 p-4 text-sm">
        Could not load the dashboard.
        <button className="ml-2 underline" onClick={() => refetch()}>Retry</button>
      </div>
    )
  }

  const { stats, projects, requests, datasets } = data
  const totalDatasets =
    stats.datasets.real + stats.datasets.synthetic + stats.datasets.mixed

  const sourceData = [
    { name: 'Real', value: stats.datasets.real },
    { name: 'Synthetic', value: stats.datasets.synthetic },
    { name: 'Mixed', value: stats.datasets.mixed },
  ]

  const requestData = [
    { name: 'Pending', count: stats.requests.pending },
    { name: 'Processing', count: stats.requests.processing },
    { name: 'Completed', count: stats.requests.completed },
    { name: 'Failed', count: stats.requests.failed },
    { name: 'Cancelled', count: stats.requests.cancelled },
  ]

  return (
    <>
      <PageHeader
        title="Dashboard"
        description={`${user?.name ? `${user.name} · ` : ''}Your DataForge workspace overview.`}
      />

      <div className="grid grid-cols-2 gap-6 lg:grid-cols-4">
        <StatCard label="Total datasets" value={String(totalDatasets)} />
        <StatCard label="Processing requests" value={String(stats.requests.processing)} />
        <StatCard label="Dataset records" value={stats.total_dataset_records.toLocaleString()} />
        <StatCard label="Exports" value={String(stats.exports)} />
      </div>

      <div className="mt-8 grid gap-4 lg:grid-cols-2">
        <ChartContainer title="Dataset sources">
          {totalDatasets === 0 ? (
            <p className="flex h-full items-center justify-center text-sm text-muted">
              No datasets available yet.
            </p>
          ) : (
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={sourceData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={50}
                  outerRadius={80}
                  stroke="none"
                >
                  {sourceData.map((entry, i) => (
                    <Cell key={entry.name} fill={SOURCE_COLORS[i]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </ChartContainer>

        <ChartContainer title="Request statuses">
          {requests.length === 0 && requestData.every(item => item.count === 0) ? (
            <p className="flex h-full items-center justify-center text-sm text-muted">
              No requests available yet.
            </p>
          ) : (
            <ResponsiveContainer>
              <BarChart data={requestData}>
                <CartesianGrid vertical={false} stroke="#e5e2da" />
                <XAxis dataKey="name" tickLine={false} axisLine={false} fontSize={11} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} fontSize={12} />
                <Tooltip />
                <Bar dataKey="count" fill="#16181a" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </ChartContainer>

        <section className="rounded-md border border-line bg-surface p-4">
          <h2 className="mb-3 text-sm font-medium">Recent requests</h2>
          {requests.length === 0 ? (
            <p className="py-4 text-sm text-muted">No requests created yet.</p>
          ) : (
            <ul className="divide-y divide-line">
              {requests.map(request => (
                <li key={request.id} className="flex items-start justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">
                      Request #{request.id} · {request.domain}
                    </p>
                    <p className="text-xs text-muted">
                      {request.record_count.toLocaleString()} records · {new Date(request.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <StatusBadge status={request.status} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-md border border-line bg-surface p-4">
          <h2 className="mb-3 text-sm font-medium">Recent projects</h2>
          {projects.length === 0 ? (
            <p className="py-4 text-sm text-muted">No projects created yet.</p>
          ) : (
            <ul className="divide-y divide-line">
              {projects.map(project => (
                <li key={project.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{project.name}</p>
                    <p className="truncate text-xs text-muted">
                      {project.description || 'No description'} · {new Date(project.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <StatusBadge status={project.status} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-md border border-line bg-surface p-4 lg:col-span-2">
          <h2 className="mb-3 text-sm font-medium">Recent datasets</h2>
          {datasets.length === 0 ? (
            <p className="py-4 text-sm text-muted">No datasets generated yet.</p>
          ) : (
            <ul className="divide-y divide-line">
              {datasets.map(dataset => (
                <li key={dataset.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{dataset.name}</p>
                    <p className="text-xs text-muted">
                      {dataset.domain} · {dataset.record_count.toLocaleString()} records · {dataset.file_format.toUpperCase()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-muted">
                    <span className="capitalize">{dataset.source_type}</span>
                    <span>·</span>
                    <span>{dataset.quality_status}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  )
}
