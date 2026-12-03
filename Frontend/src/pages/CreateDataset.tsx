import { useEffect, useState, type FormEvent } from 'react'
import { Check, Database, WandSparkles } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { getProjects, type Project } from '../services/projectService'
import { createDatasetRequest, runDatasetRequest, type DatasetRequest, type Domain, type GenerationStrategy } from '../services/dataService'
import { getWorkspacePreferences } from '../utils/preferences'

const domains: {label:string;value:Domain}[] = [
  {label:'Phishing URLs',value:'phishing'},
  {label:'Attack Logs',value:'attack_logs'},
  {label:'Vulnerable Code',value:'vulnerable_code'},
  {label:'User Behavior',value:'user_behavior'},
]
export default function CreateDataset() {
  const [projects,setProjects] = useState<Project[]>([])
  const [projectId,setProjectId] = useState('')
  const [domain,setDomain] = useState<Domain>('phishing')
  const [count,setCount] = useState(50000)
  const [requirements,setRequirements] = useState('')
  const [strategy,setStrategy] = useState<'adaptive'|GenerationStrategy>(()=>getWorkspacePreferences().defaultStrategy)
  const [format,setFormat] = useState<'csv'|'json'|'jsonl'|'parquet'|'xlsx'>(()=>getWorkspacePreferences().defaultFormat)
  const [created,setCreated] = useState<DatasetRequest|null>(null)
  const [loading,setLoading] = useState(true)
  const [saving,setSaving] = useState(false)
  const [error,setError] = useState('')
  useEffect(()=>{getProjects().then(setProjects).catch(()=>setError('Unable to load projects. Create a project first.')).finally(()=>setLoading(false))},[])
  async function submit(event:FormEvent) {
    event.preventDefault()
    if(!projectId || !requirements.trim() || saving)return
    try {
      setSaving(true);setError('')
      const request=await createDatasetRequest({
        project_id:Number(projectId),requirements:requirements.trim(),domain,record_count:count,
        ...(strategy === 'adaptive' ? {} : {strategy}),output_format:format,
      })
      setCreated(request)
    } catch { setError('Could not create the dataset request. Check the project and required fields.') }
    finally { setSaving(false) }
  }
  async function run() {
    if(!created)return
    if(getWorkspacePreferences().confirmBeforeRun && !window.confirm('Start the dataset pipeline now? This will begin processing the request.')) return
    try {setSaving(true);setError('');const result=await runDatasetRequest(created.id);setCreated(result)}
    catch {setError('The request could not be run. It may no longer be pending.')}
    finally {setSaving(false)}
  }
  return <>
    <PageHeader title="Create Dataset" description="Submit a dataset request to the DataForge backend." />
    {created && <div className="mb-4 rounded-md border border-emerald/30 bg-emerald/5 p-4 text-sm"><div className="flex items-center gap-2 text-emerald"><Check className="size-4"/>Request #{created.id} created · {created.status}</div>{created.status==='pending' && <button disabled={saving} onClick={()=>void run()} className="mt-3 rounded bg-ink px-3 py-2 text-white disabled:opacity-50">{saving?'Starting...':'Run pipeline'}</button>}</div>}
    {error && <p role="alert" className="mb-4 text-sm text-danger">{error}</p>}
    <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      <section className="space-y-5 rounded-md border border-line bg-surface p-5">
        <div><label className="mb-2 block text-sm font-medium">Project</label><select required value={projectId} onChange={e=>setProjectId(e.target.value)} disabled={loading||projects.length===0} className="h-10 w-full rounded border border-line bg-canvas px-3 text-sm"><option value="">Select a project</option>{projects.filter(p=>p.status==='active').map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></div>
        <div><label className="mb-2 block text-sm font-medium">Domain</label><div className="grid gap-2 sm:grid-cols-2">{domains.map(item=><button type="button" key={item.value} onClick={()=>setDomain(item.value)} className={`rounded border p-3 text-left text-sm ${domain===item.value?'border-emerald bg-emerald/5':'border-line bg-canvas'}`}>{item.label}</button>)}</div></div>
        <div><label className="mb-2 block text-sm font-medium">Required records</label><input type="number" min="1" max="5000000" required value={count} onChange={e=>setCount(Number(e.target.value))} className="h-10 w-full rounded border border-line bg-canvas px-3 font-mono text-sm"/></div>
        <div><label className="mb-2 block text-sm font-medium">Natural-language requirements</label><textarea required minLength={3} maxLength={5000} rows={5} value={requirements} onChange={e=>setRequirements(e.target.value)} placeholder="Describe required labels, features, class balance, quality constraints, and exclusions…" className="w-full resize-none rounded border border-line bg-canvas p-3 text-sm"/></div>
        <div><label className="mb-2 block text-sm font-medium">Generation strategy</label><div className="grid gap-2 sm:grid-cols-2">{([{value:'adaptive',label:'Adaptive',description:'Let DataForge decide from real-data coverage and quality.'},{value:'real_only',label:'Real Data Only',description:'Use acquired real records; do not generate synthetic records.'},{value:'synthetic_only',label:'Synthetic Only',description:'Generate synthetic records without acquiring real datasets.'},{value:'real_plus_synthetic',label:'Mixed Data',description:'Combine real and synthetic records to meet the target.'}] as const).map(item=><button type="button" key={item.value} onClick={()=>setStrategy(item.value)} aria-pressed={strategy===item.value} className={`rounded border p-3 text-left ${strategy===item.value?'border-emerald bg-emerald/5':'border-line bg-canvas'}`}><span className="block text-sm font-medium">{item.label}{item.value==='adaptive'?' · Recommended':''}</span><span className="mt-1 block text-xs text-muted">{item.description}</span></button>)}</div><p className="mt-2 text-xs text-muted">Features and labels are inferred from your natural-language requirements by the requirement parser.</p></div>
        <div><label className="mb-2 block text-sm font-medium">Output format</label><select value={format} onChange={e=>setFormat(e.target.value as typeof format)} className="h-10 w-full rounded border border-line bg-canvas px-3 text-sm">{['csv','json','jsonl','parquet','xlsx'].map(x=><option key={x} value={x}>{x.toUpperCase()}</option>)}</select></div>
        <button disabled={saving||loading||!projectId} className="flex h-10 items-center gap-2 rounded bg-ink px-4 text-sm font-medium text-white disabled:opacity-50"><WandSparkles className="size-4"/>{saving?'Submitting...':'Create dataset request'}</button>
      </section>
      <aside className="space-y-4"><div className="rounded-md border border-line bg-surface p-5"><h2 className="font-medium">Requirement understanding</h2><p className="mt-3 text-sm text-muted">Describe the dataset in plain language. DataForge's LLM requirement parser extracts the relevant features and labels automatically.</p><p className="mt-3 text-xs text-muted">Selected strategy: {strategy==='adaptive'?'Adaptive':strategy==='real_only'?'Real Data Only':strategy==='synthetic_only'?'Synthetic Only':'Mixed Data'}</p></div><div className="rounded-md border border-line bg-surface p-5"><Database className="size-5 text-muted"/><p className="mt-3 text-sm text-muted">A request is stored in PostgreSQL. You can start its pipeline after creation and monitor its recorded stages.</p></div></aside>
    </form>
  </>
}
