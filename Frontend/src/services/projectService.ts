
import { api } from '../api/client'

export interface Project {
  id: number
  name: string
  description: string | null
  status: 'active' | 'archived'
  owner_id: number
  created_at: string
}

export interface CreateProjectInput {
  name: string
  description?: string | null
}

export async function getProjects(): Promise<Project[]> {
  const response = await api.get<Project[]>('/projects')
  return response.data
}

export async function createProject(
  input: CreateProjectInput,
): Promise<Project> {
  const response = await api.post<Project>('/projects', input)
  return response.data
}

export async function getProject(id: number): Promise<Project> {
  const response = await api.get<Project>(`/projects/${id}`)
  return response.data
}

export async function deleteProject(id: number): Promise<void> {
  await api.delete(`/projects/${id}`)
}
