import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import AppSidebar from './AppSidebar'
import AppHeader from './AppHeader'
export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const [mobile, setMobile] = useState(false)
  return <div className="flex h-full">
    <AppSidebar collapsed={collapsed} onToggle={() => setCollapsed(c => !c)} mobileOpen={mobile} onClose={() => setMobile(false)} />
    <div className="flex min-w-0 flex-1 flex-col"><AppHeader onMenu={() => setMobile(true)} />
      <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8"><Outlet /></main></div></div>
}
