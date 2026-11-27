import { useState } from 'react'
import type { FormEvent } from 'react'
import { Check, Database, WandSparkles } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import type { DataDomain, Strategy } from '../types'

const domains: DataDomain[] = ['Phishing URLs', 'Attack Logs', 'Vulnerable Code', 'User Behavior']

export default function CreateDataset() {
  const [domain, setDomain] = useState<DataDomain>('Phishing URLs')
  const [name, setName] = useState('')
  const [count, setCount] = useState(50000)
  const [strategy, setStrategy] = useState<Strategy>('real-synthetic')
  const [submitted, setSubmitted] = useState(false)

  const submit = (event: FormEvent) => { event.preventDefault(); setSubmitted(true) }

  return <>
    <PageHeader title="Create Dataset" description="Describe a dataset request and preview the adaptive acquisition strategy." />
    {submitted && <div className="mb-4 flex items-center gap-2 rounded-md border border-emerald/30 bg-emerald/5 p-3 text-sm text-emerald"><Check className="size-4" />Dataset request created as a pending pipeline job.</div>}
    <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      <section className="space-y-5 rounded-md border border-line bg-surface p-5">
        <div><label className="mb-2 block text-sm font-medium">Dataset name</label><input required value={name} onChange={e => setName(e.target.value)} placeholder="e.g. Enterprise Phishing Corpus" className="h-10 w-full rounded border border-line bg-canvas px-3 text-sm" /></div>
        <div><label className="mb-2 block text-sm font-medium">Cybersecurity domain</label><div className="grid gap-2 sm:grid-cols-2">{domains.map(item => <button type="button" key={item} onClick={() => setDomain(item)} className={`rounded border p-3 text-left text-sm ${domain === item ? 'border-emerald bg-emerald/5' : 'border-line bg-canvas'}`}>{item}</button>)}</div></div>
        <div><label className="mb-2 block text-sm font-medium">Required records</label><input type="number" min="1" value={count} onChange={e => setCount(Number(e.target.value))} className="h-10 w-full rounded border border-line bg-canvas px-3 font-mono text-sm" /></div>
        <div><label className="mb-2 block text-sm font-medium">Natural-language requirements</label><textarea rows={5} placeholder="Describe required labels, features, class balance, quality constraints, and exclusions…" className="w-full resize-none rounded border border-line bg-canvas p-3 text-sm" /></div>
        <button className="flex h-10 items-center gap-2 rounded bg-ink px-4 text-sm font-medium text-white"><WandSparkles className="size-4" />Create dataset request</button>
      </section>
      <aside className="space-y-4">
        <div className="rounded-md border border-line bg-surface p-5"><h2 className="font-medium">Adaptive strategy</h2><div className="mt-4 space-y-2">{(['real-only','real-synthetic','synthetic-only'] as Strategy[]).map(item => <button type="button" key={item} onClick={() => setStrategy(item)} className={`w-full rounded border px-3 py-2 text-left text-sm capitalize ${strategy === item ? 'border-emerald bg-emerald/5' : 'border-line'}`}><span className="font-medium">{item.replace('-', ' + ')}</span></button>)}</div></div>
        <div className="rounded-md border border-line bg-surface p-5"><Database className="size-5 text-muted" /><p className="mt-3 text-sm text-muted">Selection is informational in this frontend prototype. The backend adaptive engine will make the final decision after discovery and quality evaluation.</p></div>
      </aside>
    </form>
  </>
}
