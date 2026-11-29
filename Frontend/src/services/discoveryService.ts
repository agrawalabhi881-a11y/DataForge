import { api } from '../api/client'

export type DiscoveryDomain =
  | 'phishing'
  | 'attack_logs'
  | 'vulnerable_code'
  | 'user_behavior'

export interface DiscoverySource {
  id: number
  name: string
  platform: string
  source_url: string
  dataset_identifier: string | null
  domain: DiscoveryDomain
  license_info: string | null
  license_status: 'unverified' | 'verified_open' | 'restricted'
  access_conditions: string | null
  source_metadata: Record<string, unknown>
  created_at: string
}

export interface DiscoveryQuery {
  domain?: DiscoveryDomain
  search?: string
  limit?: number
  offset?: number
}

export async function getDiscoverySources(
  params: DiscoveryQuery = {},
): Promise<DiscoverySource[]> {
  const response = await api.get<DiscoverySource[]>('/discovery/sources', {
    params,
  })

  return response.data
}
