export type JobStatus = 'completed' | 'running' | 'pending' | 'failed'
export interface DashboardStats { totalDatasets: number; activeJobs: number; processedDatasets: number; syntheticRecords: number }
export interface ActivityItem { id: string; message: string; time: string; status: JobStatus }
export interface DomainCount { domain: string; count: number }
export interface RealSynthetic { name: string; value: number }
export interface PipelineRun { day: string; completed: number; failed: number }
export interface ProjectSummary { id: string; name: string; domain: string; datasets: number; status: JobStatus }
export interface DashboardData { stats: DashboardStats; activity: ActivityItem[]; byDomain: DomainCount[]; realVsSynthetic: RealSynthetic[]; history: PipelineRun[]; projects: ProjectSummary[] }

export type DataDomain = 'Phishing URLs' | 'Attack Logs' | 'Vulnerable Code' | 'User Behavior'
export type Strategy = 'real-only' | 'real-synthetic' | 'synthetic-only'

export interface Project {
  id: string
  name: string
  domain: DataDomain
  description: string
  status: JobStatus
  datasets: number
  updatedAt: string
}

export interface Dataset {
  id: string
  name: string
  domain: DataDomain
  records: number
  realRecords: number
  syntheticRecords: number
  strategy: Strategy
  status: 'ready' | 'processing' | 'failed'
  createdAt: string
}

export interface DiscoveryCandidate {
  id: string
  title: string
  domain: DataDomain
  source: string
  records: number
  license: string
  coverage: number
  eligible: boolean
}

export interface PipelineJob {
  id: string
  name: string
  stage: string
  progress: number
  status: JobStatus
  updatedAt: string
}

export interface QualityReport {
  id: string
  datasetName: string
  completeness: number
  validity: number
  uniqueness: number
  consistency: number
  score: number
}

export interface User { id: string; name: string; email: string; avatarUrl?: string }
