import { useState } from 'react'
import { Search, SlidersHorizontal } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import type { DiscoveryCandidate } from '../types'

const candidates: DiscoveryCandidate[] = [
	{
		id: 'd1',
		title: 'PhishTank Verified URLs',
		domain: 'Phishing URLs',
		source: 'PhishTank',
		records: 48210,
		license: 'Public/Review',
		coverage: 92,
		eligible: true,
	},
	{
		id: 'd2',
		title: 'PhiUSIIL Phishing URL Dataset',
		domain: 'Phishing URLs',
		source: 'UCI',
		records: 235795,
		license: 'CC BY 4.0',
		coverage: 88,
		eligible: true,
	},
	{
		id: 'd3',
		title: 'CICIDS2017 Network Flows',
		domain: 'Attack Logs',
		source: 'CIC',
		records: 2830743,
		license: 'Academic use',
		coverage: 76,
		eligible: true,
	},
	{
		id: 'd4',
		title: 'Big-Vul Code Patches',
		domain: 'Vulnerable Code',
		source: 'GitHub Research',
		records: 188001,
		license: 'Verify repository terms',
		coverage: 64,
		eligible: false,
	},
]

export default function DataDiscovery() {
	const [query, setQuery] = useState('')
	const [selected, setSelected] = useState<string[]>([])
	const visible = candidates.filter(c =>
		`${c.title} ${c.source} ${c.domain}`.toLowerCase().includes(query.toLowerCase())
	)
	const toggle = (id: string) =>
		setSelected(v => (v.includes(id) ? v.filter(i => i !== id) : [...v, id]))

	return (
		<>
			<PageHeader
				title="Data Discovery"
				description="Review eligible real-data candidates before acquisition."
				action={
					<button className="flex h-9 items-center gap-2 rounded border border-line bg-surface px-3 text-sm">
						<SlidersHorizontal className="size-4" />
						Filters
					</button>
				}
			/>
			<div className="mb-4 flex h-10 items-center gap-2 rounded border border-line bg-surface px-3">
				<Search className="size-4 text-muted" />
				<input
					value={query}
					onChange={e => setQuery(e.target.value)}
					placeholder="Search sources, datasets, or domains"
					className="h-full flex-1 bg-transparent text-sm outline-none"
				/>
			</div>
			{selected.length > 0 && (
				<div className="mb-3 flex items-center justify-between rounded border border-emerald/30 bg-emerald/5 px-4 py-2 text-sm">
					<span>{selected.length} candidate(s) selected</span>
					<button className="font-medium text-emerald">Start acquisition</button>
				</div>
			)}
			<div className="overflow-hidden rounded-md border border-line bg-surface">
				<table className="w-full text-left text-sm">
					<thead className="border-b border-line bg-canvas text-xs text-muted">
						<tr>
							<th className="p-3">Dataset</th>
							<th>Domain</th>
							<th>Source</th>
							<th>Records</th>
							<th>Coverage</th>
							<th>Eligibility</th>
						</tr>
					</thead>
					<tbody>
						{visible.map(candidate => (
							<tr
								key={candidate.id}
								className="border-b border-line last:border-0"
							>
								<td className="p-3">
									<label className="flex items-center gap-3">
										<input
											type="checkbox"
											checked={selected.includes(candidate.id)}
											onChange={() => toggle(candidate.id)}
										/>
										<span className="font-medium">{candidate.title}</span>
									</label>
								</td>
								<td>{candidate.domain}</td>
								<td>{candidate.source}</td>
								<td className="font-mono">
									{candidate.records.toLocaleString()}
								</td>
								<td>{candidate.coverage}%</td>
								<td>
									<span
										className={`rounded px-2 py-1 text-xs ${
											candidate.eligible
												? 'bg-emerald/10 text-emerald'
												: 'bg-warn/10 text-warn'
										}`}
									>
										{candidate.eligible ? 'Eligible' : 'Review'}
									</span>
								</td>
							</tr>
						))}
					</tbody>
				</table>
			</div>
		</>
	)
}
