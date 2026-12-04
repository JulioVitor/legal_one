import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'

export function PlatformRoute() {
  const { isAuthenticated, isPlatformAdmin } = useAuth()
  if (!isAuthenticated) return <Navigate to="/login" replace />
  if (!isPlatformAdmin) return <Navigate to="/" replace />
  return <Outlet />
}