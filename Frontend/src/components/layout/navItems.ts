import { LayoutDashboard, FolderKanban, PlusSquare, Search, Workflow, Table2, ShieldCheck, Download, Settings, BookOpen, Info, BrainCircuit, MessageSquare } from 'lucide-react'
export const navGroups = [
  { label: 'Overview', items: [{ to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard }] },
  { label: 'Workspace', items: [
    { to: '/projects', label: 'Projects', icon: FolderKanban }, { to: '/create-dataset', label: 'Create Dataset', icon: PlusSquare },
    { to: '/discovery', label: 'Data Discovery', icon: Search }, { to: '/pipelines', label: 'Pipelines', icon: Workflow }] },
  { label: 'Data Management', items: [
    { to: '/datasets', label: 'Datasets', icon: Table2 }, { to: '/quality', label: 'Quality Reports', icon: ShieldCheck },
    { to: '/intelligence', label: 'Dataset Intelligence', icon: BrainCircuit },
    { to: '/exports', label: 'Exports', icon: Download }] },
  { label: 'Reference', items: [
    { to: '/data-dictionary', label: 'Data Dictionary', icon: BookOpen }, { to: '/about', label: 'About', icon: Info }] },
  { label: 'System', items: [
    { to: '/feedback', label: 'Feedback', icon: MessageSquare },
    { to: '/settings', label: 'Settings', icon: Settings }] },
]
