import { useState } from 'react'
import { Download, Search } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import type { Dataset } from '../types'

const initialDatasets: Dataset[] = [
	{
		id: 'DF-2401',
		name: 'Phishing URLs — v2',
		domain: 'Phishing URLs',
		records: 50000,
		realRecords: 35000,
		syntheticRecords: 15000,
		strategy: 'real-synthetic',
		status: 'ready',
		createdAt: 'Today, 10:42',
	},
	{
		id: 'DF-2398',
		name: 'Lateral Movement Events',
		domain: 'Attack Logs',
		records: 120000,
		realRecords: 120000,
		syntheticRecords: 0,
		strategy: 'real-only',
		status: 'ready',
		createdAt: 'Yesterday',
	},
	{
		id: 'DF-2389',
		name: 'Secure Code Baseline',
		domain: 'Vulnerable Code',
		records: 40000,
		realRecords: 0,
		syntheticRecords: 40000,
		strategy: 'synthetic-only',
		status: 'processing',
		createdAt: 'Nov 18',
	},
]

export default function Datasets() {
	const [query, setQuery] = useState('')
	const visible = initialDatasets.filter(d =>
		`${d.name} ${d.domain}`.toLowerCase().includes(query.toLowerCase())
	)
	return (
		<>
			<PageHeader
				title="Datasets"
				description="Browse standardized datasets and inspect real/synthetic provenance."
			/>
			<div className="mb-4 flex h-10 items-center gap-2 rounded border border-line bg-surface px-3">
				<Search className="size-4 text-muted" />
				<input
					value={query}
					onChange={e => setQuery(e.target.value)}
					placeholder="Search datasets"
					className="h-full flex-1 bg-transparent text-sm outline-none"
				/>
			</div>
			<div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
				{visible.map(dataset => (
					<article
						key={dataset.id}
						className="rounded-md border border-line bg-surface p-5"
					>
						<div className="flex items-start justify-between">
							<span className="font-mono text-xs text-muted">{dataset.id}</span>
							<span
								className={`rounded px-2 py-1 text-xs ${
									dataset.status === 'ready'
										? 'bg-emerald/10 text-emerald'
										: dataset.status === 'processing'
										? 'bg-lime/40 text-ink'
										: 'bg-danger/10 text-danger'
								}`}
							>
								{dataset.status}
							</span>
						</div>
						<h2 className="mt-4 font-semibold">{dataset.name}</h2>
						<p className="mt-1 text-sm text-muted">{dataset.domain}</p>
						<dl className="mt-5 grid grid-cols-2 gap-3 border-t border-line pt-4 text-sm">
							<div>
								<dt className="text-xs text-muted">Records</dt>
								<dd className="mt-1 font-mono">
									{dataset.records.toLocaleString()}
								</dd>
							</div>
							<div>
								<dt className="text-xs text-muted">Real / Synthetic</dt>
								<dd className="mt-1 font-mono">
									{dataset.realRecords.toLocaleString()} /{' '}
									{dataset.syntheticRecords.toLocaleString()}
								</dd>
							</div>
						</dl>
						<div className="mt-4 flex items-center justify-between">
							<span className="rounded bg-canvas px-2 py-1 text-xs capitalize">
								{dataset.strategy.replace('-', ' + ')}
							</span>
							<button
								aria-label={`Download ${dataset.name}`}
								disabled={dataset.status !== 'ready'}
								className="rounded p-2 text-muted hover:bg-canvas disabled:opacity-40"
							>
								<Download className="size-4" />
							</button>
						</div>
					</article>
				))}
			</div>
		</>
	)
}
