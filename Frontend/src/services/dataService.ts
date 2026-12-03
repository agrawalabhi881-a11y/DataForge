import { api } from '../api/client'

export type Domain = 'phishing' | 'attack_logs' | 'vulnerable_code' | 'user_behavior'
export type RequestStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'
export type SourceType = 'real' | 'synthetic' | 'mixed'
export type GenerationStrategy = 'real_only' | 'synthetic_only' | 'real_plus_synthetic'

export interface DatasetRequest {
  id: number
  project_id: number
  requirements: string
  domain: Domain
  record_count: number
  required_features: string[]
  required_labels: string[]
  output_format: 'csv' | 'json' | 'jsonl' | 'parquet' | 'xlsx'
  strategy: string | null
  status: RequestStatus
  created_at: string
}
export interface Dataset {
  id: number
  dataset_code: string | null
  project_id: number
  request_id: number | null
  name: string
  domain: Domain
  dataset_type: string
  record_count: number
  features: string[]
  storage_uri: string | null
  file_format: string
  stage: string
  source_type: SourceType
  quality_status: string
  schema_version: string
  created_at: string
}
export interface QualityReport {
  id: number
  dataset_id: number
  completeness_score: number | null
  validity_score: number | null
  uniqueness_score: number | null
  consistency_score: number | null
  class_distribution: Record<string, number>
  validation_results: Record<string, unknown>
  warnings: string[]
  report_location: string | null
  created_at: string
}
export interface PipelineStage {
  id: number
  stage: string
  status: string
  message: string | null
  started_at: string | null
  completed_at: string | null
}
export interface ExportRecord {
  id: number
  dataset_id: number
  file_format: string
  export_location: string | null
  status: string
  error_message: string | null
  created_at: string
  completed_at: string | null
}
export interface CreateRequest {
  project_id: number
  requirements: string
  domain: Domain
  record_count: number
  required_features: string[]
  required_labels: string[]
  output_format: DatasetRequest['output_format']
  strategy?: GenerationStrategy
}

export const listDatasets = async (projectId?: number) =>
  (await api.get<Dataset[]>('/datasets', { params: { limit: 100, project_id: projectId } })).data

export const listRequests = async (projectId?: number) =>
  (await api.get<DatasetRequest[]>('/requests', { params: { limit: 100, project_id: projectId } })).data

export const createDatasetRequest = async (body: CreateRequest) =>
  (await api.post<DatasetRequest>('/requests', body)).data

export const runDatasetRequest = async (id: number) =>
  (await api.post<DatasetRequest>(`/requests/${id}/run`)).data

export const getRequestStages = async (id: number) =>
  (await api.get<PipelineStage[]>(`/requests/${id}/stages`)).data

export const getQualityReport = async (id: number) =>
  (await api.get<QualityReport>(`/datasets/${id}/quality`)).data

export const listDatasetExports = async (id: number) =>
  (await api.get<ExportRecord[]>(`/datasets/${id}/exports`)).data

export const createDatasetExport = async (
  id: number,
  file_format: ExportRecord['file_format'],
) => (await api.post<ExportRecord>(`/datasets/${id}/exports`, { file_format })).data

export interface DatasetLineage {
  id: number
  dataset_id: number
  record_ref: string | null
  source_type: SourceType
  original_source_id: number | null
  generation_method: string | null
  transformation_history: string[]
  created_at: string
}

export const getDataset = async (id: number) =>
  (await api.get<Dataset>(`/datasets/${id}`)).data

export const getDatasetLineage = async (id: number) =>
  (await api.get<DatasetLineage[]>(`/datasets/${id}/lineage`)).data


export const downloadDatasetExport = async (id: number, format: string) => {
  const response = await api.get<Blob>(`/exports/${id}/download`, { responseType: 'blob' })
  const url = URL.createObjectURL(response.data)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `dataforge-export-${id}.${format}`
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}
