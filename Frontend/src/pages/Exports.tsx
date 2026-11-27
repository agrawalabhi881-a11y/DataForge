import { FileArchive, FileJson, TableProperties } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'

const exports = [
  { id:'EXP-88', name:'Phishing URLs — v2', format:'CSV', size:'18.4 MB', records:50000, icon:TableProperties },
  { id:'EXP-87', name:'Lateral Movement Events', format:'Parquet', size:'42.1 MB', records:120000, icon:FileArchive },
  { id:'EXP-84', name:'Secure Code Baseline', format:'JSON Lines', size:'12.7 MB', records:40000, icon:FileJson },
]

export default function Exports() {
  return <><PageHeader title="Exports" description="Download completed datasets and their associated metadata." />
    <div className="overflow-hidden rounded-md border border-line bg-surface"><table className="w-full text-left text-sm"><thead className="border-b border-line bg-canvas text-xs text-muted"><tr><th className="p-3">Export</th><th>Format</th><th>Records</th><th>Size</th><th></th></tr></thead><tbody>{exports.map(item => { const Icon=item.icon; return <tr key={item.id} className="border-b border-line last:border-0"><td className="p-3"><div className="flex items-center gap-3"><div className="grid size-8 place-items-center rounded bg-canvas"><Icon className="size-4" /></div><div><div className="font-medium">{item.name}</div><div className="font-mono text-xs text-muted">{item.id}</div></div></div></td><td>{item.format}</td><td className="font-mono">{item.records.toLocaleString()}</td><td className="text-muted">{item.size}</td><td className="pr-3 text-right"><button className="rounded border border-line px-3 py-1.5 text-xs font-medium hover:bg-canvas">Download</button></td></tr> })}</tbody></table></div>
  </>
}
