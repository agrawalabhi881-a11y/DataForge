import { NavLink } from 'react-router-dom'
import { PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { navGroups } from './navItems'
import { useAuth } from '../../context/AuthContext'
import UserMenu, { initials } from '../auth/UserMenu'
interface Props { collapsed: boolean; onToggle: () => void; mobileOpen: boolean; onClose: () => void }
export default function AppSidebar({ collapsed, onToggle, mobileOpen, onClose }: Props) {
  const { user } = useAuth()
  return <>
    {mobileOpen && <div className="fixed inset-0 z-30 bg-black/40 lg:hidden" onClick={onClose} aria-hidden />}
    <aside aria-label="Primary" className={`fixed inset-y-0 left-0 z-40 flex w-60 flex-col bg-charcoal text-white/80 transition-all duration-200 lg:static
      ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'} ${collapsed ? 'lg:w-16' : 'lg:w-60'}`}>
      <div className="flex h-14 items-center gap-2 border-b border-white/10 px-4">
        <div className="grid size-7 shrink-0 place-items-center rounded bg-lime font-mono text-sm font-semibold text-charcoal">D</div>
        <span className={`font-semibold tracking-tight text-white ${collapsed ? 'lg:sr-only' : ''}`}>DataForge</span>
      </div>
      <nav className="flex-1 space-y-5 overflow-y-auto px-2 py-4">
        {navGroups.map(g => <div key={g.label}>
          {!collapsed && <div className="px-3 pb-1 text-[10px] font-medium uppercase tracking-widest text-white/35">{g.label}</div>}
          {g.items.map(({ to, label, icon: Icon }) =>
            <NavLink key={to} to={to} onClick={onClose} title={collapsed ? label : undefined}
              className={({ isActive }) => `relative flex items-center gap-3 rounded px-3 py-2 transition-colors hover:bg-charcoal-2 hover:text-white ${isActive ? 'bg-charcoal-2 text-white before:absolute before:inset-y-1.5 before:left-0 before:w-0.5 before:rounded before:bg-lime' : ''}`}>
              <Icon className="size-4 shrink-0" /><span className={collapsed ? 'lg:sr-only' : ''}>{label}</span>
            </NavLink>)}</div>)}
      </nav>
      <div className="border-t border-white/10 p-3">
        {user && <UserMenu align="left" trigger={<div className="flex w-full items-center gap-3 text-left">
          {user.avatarUrl ? <img src={user.avatarUrl} alt="" className="size-8 shrink-0 rounded-full object-cover" /> : <div className="grid size-8 shrink-0 place-items-center rounded-full bg-charcoal-2 text-xs text-white">{initials(user.name)}</div>}
          {!collapsed && <div className="min-w-0 text-xs"><div className="truncate text-white">{user.name}</div><div className="truncate text-white/40">{user.email}</div></div>}
        </div>} />}
        <button onClick={onToggle} className="mt-3 hidden w-full items-center justify-center rounded py-1.5 text-white/50 hover:bg-charcoal-2 hover:text-white lg:flex" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
          {collapsed ? <PanelLeftOpen className="size-4" /> : <PanelLeftClose className="size-4" />}</button>
      </div>
    </aside></>
}
