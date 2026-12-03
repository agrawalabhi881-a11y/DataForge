import { useState } from 'react'
import { Check, Database, FileDown, ShieldCheck, UserRound } from 'lucide-react'
import PageHeader from '../components/common/PageHeader'
import { useAuth } from '../context/AuthContext'
import { getWorkspacePreferences, saveWorkspacePreferences, type WorkspacePreferences } from '../utils/preferences'

const strategies: { value: WorkspacePreferences['defaultStrategy']; label: string; detail: string }[] = [
  { value: 'adaptive', label: 'Adaptive', detail: 'Let DataForge choose based on real-data coverage and quality.' },
  { value: 'real_only', label: 'Real data only', detail: 'Do not generate synthetic records.' },
  { value: 'synthetic_only', label: 'Synthetic only', detail: 'Generate records without acquiring real datasets.' },
  { value: 'real_plus_synthetic', label: 'Mixed data', detail: 'Combine real and synthetic records to meet the target.' },
]

export default function Settings() {
  const { user } = useAuth()
  const [preferences, setPreferences] = useState<WorkspacePreferences>(() => getWorkspacePreferences())
  const [saved, setSaved] = useState(false)
  function update<K extends keyof WorkspacePreferences>(key: K, value: WorkspacePreferences[K]) {
    setPreferences(current => ({ ...current, [key]: value }))
    setSaved(false)
  }
  function save() {
    try { saveWorkspacePreferences(preferences); setSaved(true) }
    catch { setSaved(false) }
  }
  return <>
    <PageHeader title="Settings" description="Manage your local workspace defaults. Backend connection details are managed by the deployment and are not editable here." />
    <div className="max-w-3xl space-y-5">
      <section className="rounded-md border border-line bg-surface p-5">
        <div className="flex items-center gap-2"><UserRound className="size-5 text-muted"/><h2 className="font-semibold">Account</h2></div>
        <div className="mt-4 flex items-center gap-3">{user?.avatarUrl ? <img src={user.avatarUrl} alt="" className="size-11 rounded-full object-cover"/> : <div className="grid size-11 place-items-center rounded-full bg-canvas"><UserRound className="size-5 text-muted"/></div>}
          <div className="min-w-0"><p className="truncate text-sm font-medium">{user?.name ?? 'Signed-in user'}</p><p className="truncate text-xs text-muted">{user?.email ?? 'Account details unavailable'}</p></div>
        </div>
        <p className="mt-3 text-xs text-muted">Your account is managed through the configured sign-in provider.</p>
      </section>
      <section className="rounded-md border border-line bg-surface p-5">
        <div className="flex items-center gap-2"><Database className="size-5 text-muted"/><h2 className="font-semibold">Dataset creation defaults</h2></div>
        <p className="mt-1 text-sm text-muted">These preferences preselect options on Create Dataset. You can still change them for each request.</p>
        <label className="mb-2 mt-4 block text-sm font-medium" htmlFor="default-strategy">Default generation strategy</label>
        <select id="default-strategy" value={preferences.defaultStrategy} onChange={event=>update('defaultStrategy',event.target.value as WorkspacePreferences['defaultStrategy'])} className="h-10 w-full rounded border border-line bg-canvas px-3 text-sm">{strategies.map(item=><option key={item.value} value={item.value}>{item.label}</option>)}</select>
        <p className="mt-2 text-xs text-muted">{strategies.find(item=>item.value===preferences.defaultStrategy)?.detail}</p>
        <label className="mb-2 mt-4 block text-sm font-medium" htmlFor="default-format">Default output format</label>
        <select id="default-format" value={preferences.defaultFormat} onChange={event=>update('defaultFormat',event.target.value as WorkspacePreferences['defaultFormat'])} className="h-10 w-full rounded border border-line bg-canvas px-3 text-sm">{['csv','json','jsonl','parquet','xlsx'].map(format=><option key={format} value={format}>{format.toUpperCase()}</option>)}</select>
      </section>
      <section className="rounded-md border border-line bg-surface p-5">
        <div className="flex items-center gap-2"><ShieldCheck className="size-5 text-muted"/><h2 className="font-semibold">Pipeline safety</h2></div>
        <label className="mt-4 flex items-start gap-3 text-sm"><input type="checkbox" checked={preferences.confirmBeforeRun} onChange={event=>update('confirmBeforeRun',event.target.checked)} className="mt-0.5 size-4 accent-emerald"/><span><span className="font-medium">Confirm before starting a pipeline</span><span className="mt-1 block text-xs text-muted">Show a confirmation before a pending dataset request starts processing.</span></span></label>
      </section>
      <div className="flex flex-wrap items-center gap-3"><button onClick={save} className="inline-flex h-10 items-center gap-2 rounded bg-ink px-4 text-sm font-medium text-white"><FileDown className="size-4"/>Save preferences</button>{saved && <span role="status" className="inline-flex items-center gap-1.5 text-sm text-emerald"><Check className="size-4"/>Preferences saved on this browser.</span>}</div>
      <p className="text-xs text-muted">These workspace preferences are stored in this browser only. They do not change server configuration or affect other users.</p>
    </div>
  </>
}
