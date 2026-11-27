import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { LogOut, Settings } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'

export function initials(name: string) {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase()
}

export default function UserMenu({ trigger, align = 'right' }: { trigger: ReactNode; align?: 'left' | 'right' }) {
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)
  const { user, logout } = useAuth()

  useEffect(() => {
    if (!open) return
    const outside = (event: MouseEvent) => { if (!root.current?.contains(event.target as Node)) setOpen(false) }
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', outside)
    document.addEventListener('keydown', escape)
    return () => { document.removeEventListener('mousedown', outside); document.removeEventListener('keydown', escape) }
  }, [open])

  if (!user) return null
  return <div ref={root} className="relative">
    <button type="button" onClick={() => setOpen(value => !value)} aria-haspopup="menu" aria-expanded={open} className="rounded focus-visible:outline-none">{trigger}</button>
    {open && <div role="menu" className={`absolute z-50 mt-2 w-64 rounded-md border border-line bg-surface p-2 shadow-lg ${align === 'right' ? 'right-0' : 'left-0'}`}>
      <div className="border-b border-line px-3 py-2"><p className="truncate text-sm font-medium text-ink">{user.name}</p><p className="truncate text-xs text-muted">{user.email}</p></div>
      <Link role="menuitem" to="/settings" onClick={() => setOpen(false)} className="mt-1 flex items-center gap-2 rounded px-3 py-2 text-sm hover:bg-canvas"><Settings className="size-4" />Settings</Link>
      <button role="menuitem" onClick={logout} className="flex w-full items-center gap-2 rounded px-3 py-2 text-left text-sm text-danger hover:bg-danger/5"><LogOut className="size-4" />Sign out</button>
    </div>}
  </div>
}
