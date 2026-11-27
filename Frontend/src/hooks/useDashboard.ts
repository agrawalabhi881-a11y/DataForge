import { useQuery } from '@tanstack/react-query'
import { getDashboard } from '../services/dashboardService'
import { useAuth } from '../context/AuthContext'

export const useDashboard = () => {
  const { user } = useAuth()
  return useQuery({
    queryKey: ['dashboard', user?.id],
    queryFn: () => getDashboard(user?.id),
  })
}
