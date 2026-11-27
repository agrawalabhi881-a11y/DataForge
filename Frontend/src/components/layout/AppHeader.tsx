import { Menu, Search } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import UserMenu, { initials } from '../auth/UserMenu'

export default function AppHeader({ onMenu }: { onMenu: () => void }) {
  const { user } = useAuth()
  return <header className="flex h-14 items-center gap-3 border-b border-line bg-surface px-4">
    <button onClick={onMenu} className="rounded p-1.5 hover:bg-canvas lg:hidden" aria-label="Open navigation"><Menu className="size-5" /></button>
    <label className="relative max-w-sm flex-1"><span className="sr-only">Search</span>
      <Search className="absolute left-2.5 top-2.5 size-4 text-muted" />
      <input placeholder="Search datasets, projects…" className="h-9 w-full rounded border border-line bg-canvas pl-8 pr-3 text-sm placeholder:text-muted" /></label>
    {user && <UserMenu trigger={<div className="flex items-center gap-2 rounded p-1 hover:bg-canvas">
      {user.avatarUrl ? <img src={user.avatarUrl} alt="" className="size-8 rounded-full object-cover" /> : <div className="grid size-8 place-items-center rounded-full bg-charcoal text-xs text-white">{initials(user.name)}</div>}
      <div className="hidden text-left sm:block"><div className="max-w-32 truncate text-xs font-medium">{user.name}</div><div className="max-w-32 truncate text-[11px] text-muted">{user.email}</div></div>
    </div>} />}
  </header>
}
