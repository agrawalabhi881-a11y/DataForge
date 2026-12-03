import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from '../components/layout/AppLayout'
import ProtectedRoute from '../components/auth/ProtectedRoute'
import { useAuth } from '../context/AuthContext'
import Login from '../pages/Login'
import AuthCallback from '../pages/AuthCallback'
import Dashboard from '../pages/Dashboard'
import Projects from '../pages/Projects'
import ProjectDetails from '../pages/ProjectDetails'
import CreateDataset from '../pages/CreateDataset'
import DataDiscovery from '../pages/DataDiscovery'
import Pipelines from '../pages/Pipelines'
import Datasets from '../pages/Datasets'
import DatasetDetails from '../pages/DatasetDetails'
import Quality from '../pages/Quality'
import DatasetIntelligence from '../pages/DatasetIntelligence'
import Exports from '../pages/Exports'
import Settings from '../pages/Settings'
import DataDictionary from '../pages/DataDictionary'
import About from '../pages/About'
import Feedback from '../pages/Feedback'

export default function AppRoutes() {
  const { isLoading } = useAuth()
  if (isLoading) return <main className="grid min-h-screen place-items-center bg-canvas" aria-busy="true"><div className="flex items-center gap-3 text-sm text-muted"><span className="size-5 animate-spin rounded-full border-2 border-line border-t-emerald" />Restoring session…</div></main>

  return <Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/auth/callback" element={<AuthCallback />} />
    <Route element={<ProtectedRoute />}>
      <Route element={<AppLayout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/:projectId" element={<ProjectDetails />} />
        <Route path="/create-dataset" element={<CreateDataset />} />
        <Route path="/discovery" element={<DataDiscovery />} />
        <Route path="/pipelines" element={<Pipelines />} />
        <Route path="/datasets" element={<Datasets />} />
        <Route path="/datasets/:datasetId" element={<DatasetDetails />} />
        <Route path="/quality" element={<Quality />} />
        <Route path="/intelligence" element={<DatasetIntelligence />} />
        <Route path="/exports" element={<Exports />} />
        <Route path="/data-dictionary" element={<DataDictionary />} />
        <Route path="/about" element={<About />} />
        <Route path="/feedback" element={<Feedback />} />
        <Route path="/settings" element={<Settings />} />
      </Route>
    </Route>
  </Routes>
}
