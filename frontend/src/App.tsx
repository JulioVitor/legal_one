import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './lib/auth'
import { ProtectedRoute } from './components/ProtectedRoute'
import { PlatformRoute } from './components/PlatformRoute'
import { Layout } from './components/Layout'
import { Login } from './routes/Login'
import { Dashboard } from './routes/Dashboard'
import { PlatformLayout } from './routes/platform/PlatformLayout'
import { PlatformOrganizations } from './routes/platform/Organizations'
import { PlatformOrganizationDetail } from './routes/platform/OrganizationDetail'
import { PlatformRequests } from './routes/platform/Requests'

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<Layout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/users" element={<div>Em breve (Fase 3)</div>} />
          </Route>
        </Route>
        <Route element={<PlatformRoute />}>
          <Route path="/platform" element={<PlatformLayout />}>
            <Route index element={<Navigate to="/platform/organizations" replace />} />
            <Route path="organizations" element={<PlatformOrganizations />} />
            <Route path="organizations/:id" element={<PlatformOrganizationDetail />} />
            <Route path="requests" element={<PlatformRequests />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  )
}