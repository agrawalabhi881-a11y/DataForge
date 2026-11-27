import { useState } from 'react'
import PageHeader from '../components/common/PageHeader'

export default function Settings() {
  const [apiUrl,setApiUrl]=useState('http://localhost:8000')
  const [notifications,setNotifications]=useState(true)
  const [saved,setSaved]=useState(false)
  return <><PageHeader title="Settings" description="Configure local workspace preferences and API integration." />
    {saved && <div className="mb-4 rounded border border-emerald/30 bg-emerald/5 p-3 text-sm text-emerald">Frontend preferences saved for this session.</div>}
    <div className="max-w-2xl space-y-4"><section className="rounded-md border border-line bg-surface p-5"><h2 className="font-medium">Backend connection</h2><label className="mt-4 block text-sm text-muted">API base URL</label><input value={apiUrl} onChange={e=>setApiUrl(e.target.value)} className="mt-2 h-10 w-full rounded border border-line bg-canvas px-3 font-mono text-sm" /></section>
      <section className="rounded-md border border-line bg-surface p-5"><h2 className="font-medium">Workspace notifications</h2><label className="mt-4 flex items-center justify-between text-sm"><span>Notify when pipeline jobs complete</span><input type="checkbox" checked={notifications} onChange={e=>setNotifications(e.target.checked)} className="size-4 accent-emerald" /></label></section>
      <button onClick={()=>setSaved(true)} className="h-10 rounded bg-ink px-4 text-sm font-medium text-white">Save settings</button>
    </div>
  </>
}
