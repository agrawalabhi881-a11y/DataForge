import { api } from '../api/client'
import { mockDashboard } from '../data/mock'
import type { DashboardData } from '../types'

// ASSUMED endpoint (unconfirmed): GET /dashboard. Set USE_MOCK = false once the FastAPI contract exists.
const USE_MOCK = true

export async function getDashboard(userId?: string): Promise<DashboardData> {
  if (USE_MOCK) {
    await new Promise(resolve => setTimeout(resolve, 400))
    return mockDashboard
  }
  // ASSUMED / unconfirmed: user identity is carried by the authenticated credential.
  return (await api.get<DashboardData>('/dashboard', { params: userId ? { userId } : undefined })).data
}
