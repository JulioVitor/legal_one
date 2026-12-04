import { useAuth } from '../lib/auth'

export function Dashboard() {
  const { user } = useAuth()
  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Dashboard</h1>
      <p className="text-gray-600">
        Bem-vindo! Seu user ID: <code className="text-sm bg-gray-100 px-2 py-1 rounded">{user?.sub}</code>
      </p>
      <div className="mt-8 p-6 bg-white rounded-lg border border-gray-200 text-gray-500">
        Os widgets do dashboard serão implementados na Fase 6.
      </div>
    </div>
  )
}