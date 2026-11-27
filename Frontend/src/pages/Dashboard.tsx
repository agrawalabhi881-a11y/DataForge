import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import PageHeader from '../components/common/PageHeader'
import StatCard from '../components/common/StatCard'
import StatusBadge from '../components/common/StatusBadge'
import ChartContainer from '../components/common/ChartContainer'
import { useDashboard } from '../hooks/useDashboard'
import { useAuth } from '../context/AuthContext'
const PIE = ['#16181a', '#b6f23c']
export default function Dashboard() {
  const { data, isLoading, isError, refetch } = useDashboard()
  const { user } = useAuth()
  if (isLoading) return <div className="space-y-4" aria-busy="true">{[0, 1, 2].map(i => <div key={i} className="h-24 animate-pulse rounded bg-line" />)}</div>
  if (isError || !data) return <div role="alert" className="rounded border border-danger/30 bg-danger/5 p-4 text-sm">Could not load the dashboard. <button className="underline" onClick={() => refetch()}>Retry</button></div>
  const { stats: s } = data
  return <>
    <PageHeader title="Dashboard" description={`${user?.name ? `${user.name} · ` : ''}Operational overview. Figures shown are demonstration data, not backend results.`} />
    <div className="grid grid-cols-2 gap-6 lg:grid-cols-4">
      <StatCard label="Total datasets" value={String(s.totalDatasets)} />
      <StatCard label="Active jobs" value={String(s.activeJobs)} />
      <StatCard label="Processed" value={String(s.processedDatasets)} />
      <StatCard label="Synthetic records" value={s.syntheticRecords.toLocaleString()} />
    </div>
    <div className="mt-8 grid gap-4 lg:grid-cols-3">
      <ChartContainer title="Pipeline executions (7 days)" className="lg:col-span-2">
        <ResponsiveContainer><BarChart data={data.history}><CartesianGrid vertical={false} stroke="#e5e2da" />
          <XAxis dataKey="day" tickLine={false} axisLine={false} fontSize={12} /><YAxis tickLine={false} axisLine={false} fontSize={12} width={24} />
          <Tooltip cursor={{ fill: '#f0ede5' }} /><Bar dataKey="completed" stackId="a" fill="#16181a" /><Bar dataKey="failed" stackId="a" fill="#c4412f" /></BarChart></ResponsiveContainer>
      </ChartContainer>
      <ChartContainer title="Real vs synthetic (%)">
        <ResponsiveContainer><PieChart><Pie data={data.realVsSynthetic} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80} stroke="none">
          {data.realVsSynthetic.map((_, i) => <Cell key={i} fill={PIE[i]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer>
      </ChartContainer>
      <ChartContainer title="Datasets by domain">
        <ResponsiveContainer><BarChart data={data.byDomain} layout="vertical"><XAxis type="number" hide />
          <YAxis dataKey="domain" type="category" tickLine={false} axisLine={false} fontSize={12} width={100} /><Tooltip cursor={{ fill: '#f0ede5' }} />
          <Bar dataKey="count" fill="#0f9d6b" radius={[0, 2, 2, 0]} /></BarChart></ResponsiveContainer>
      </ChartContainer>
      <section className="rounded-md border border-line bg-surface p-4"><h2 className="mb-3 text-sm font-medium">Recent activity</h2>
        <ul className="divide-y divide-line">{data.activity.map(a => <li key={a.id} className="flex items-start justify-between gap-3 py-2.5">
          <div><p className="text-sm">{a.message}</p><p className="text-xs text-muted">{a.time}</p></div><StatusBadge status={a.status} /></li>)}</ul></section>
      <section className="rounded-md border border-line bg-surface p-4"><h2 className="mb-3 text-sm font-medium">Recent projects</h2>
        <ul className="divide-y divide-line">{data.projects.map(p => <li key={p.id} className="flex items-center justify-between py-2.5">
          <div><p className="text-sm font-medium">{p.name}</p><p className="text-xs text-muted">{p.domain} · {p.datasets} datasets</p></div><StatusBadge status={p.status} /></li>)}</ul></section>
    </div></>
}
