import { api } from '../api/client'
import type { Project } from './projectService'

export interface DashboardStats {
  projects: {
    active: number
    archived: number
  }
  requests: {
    pending: number
    processing: number
    completed: number
    failed: number
    cancelled: number
  }
  strategies: {
    real_only: number
    real_plus_synthetic: number
    synthetic_only: number
  }
  datasets: {
    real: number
    synthetic: number
    mixed: number
  }
  total_dataset_records: number
  exports: number
}

export interface RecentRequest {
  id: number
  project_id: number
  requirements: string
  domain: string
  record_count: number
  strategy: string | null
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'
  created_at: string
}

export interface RecentDataset {
  id: number
  dataset_code: string | null
  project_id: number
  name: string
  domain: string
  record_count: number
  file_format: string
  source_type: 'real' | 'synthetic' | 'mixed'
  quality_status: string
  created_at: string
}

export interface DashboardData {
  stats: DashboardStats
  projects: Project[]
  requests: RecentRequest[]
  datasets: RecentDataset[]
}

export async function getDashboard(): Promise<DashboardData> {
  const [stats, projects, requests, datasets] = await Promise.all([
    api.get<DashboardStats>('/dashboard/stats'),
    api.get<Project[]>('/projects', { params: { limit: 5 } }),
    api.get<RecentRequest[]>('/requests', { params: { limit: 5 } }),
    api.get<RecentDataset[]>('/datasets', { params: { limit: 5 } }),
  ])

  return {
    stats: stats.data,
    projects: projects.data,
    requests: requests.data,
    datasets: datasets.data,
  }
}
