import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { useAuth } from '../lib/auth'
import { Link } from 'react-router-dom'
import { Users, Briefcase, MessageSquare, Activity } from 'lucide-react'

interface DashboardSummary {
  counts: {
    clients: number
    cases: number
    active_cases: number
    interactions: number
  }
  recent_cases: {
    id: string
    number: string
    title: string
    status: string
    created_at: string
  }[]
}

export function Dashboard() {
  const { user } = useAuth()

  const { data, isLoading } = useQuery({
    queryKey: ['dashboard', 'summary'],
    queryFn: () => apiFetch<DashboardSummary>('/dashboard/summary'),
  })

  if (isLoading) {
    return <div className="text-gray-500">Carregando...</div>
  }

  const counts = data?.counts ?? { clients: 0, cases: 0, active_cases: 0, interactions: 0 }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-sm text-gray-600 mt-1">
          Bem-vindo de volta! Aqui está o resumo do seu escritório.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <StatCard
          label="Clientes ativos"
          value={counts.clients}
          icon={<Users className="text-blue-600" size={20} />}
          color="bg-blue-50"
        />
        <StatCard
          label="Processos"
          value={counts.cases}
          icon={<Briefcase className="text-purple-600" size={20} />}
          color="bg-purple-50"
        />
        <StatCard
          label="Processos ativos"
          value={counts.active_cases}
          icon={<Activity className="text-green-600" size={20} />}
          color="bg-green-50"
        />
        <StatCard
          label="Interações"
          value={counts.interactions}
          icon={<MessageSquare className="text-orange-600" size={20} />}
          color="bg-orange-50"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Processos recentes</h2>
            <Link to="/cases" className="text-sm text-primary-600 hover:text-primary-700">
              Ver todos →
            </Link>
          </div>
          <div className="space-y-3">
            {data?.recent_cases.length === 0 && (
              <p className="text-sm text-gray-500">Nenhum processo cadastrado.</p>
            )}
            {data?.recent_cases.map((c) => (
              <Link
                key={c.id}
                to={`/cases/${c.id}`}
                className="block p-3 rounded-md hover:bg-gray-50 border border-gray-100"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-900">{c.title}</span>
                  <span className="text-xs text-gray-500">
                    {new Date(c.created_at).toLocaleDateString('pt-BR')}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mt-1 font-mono">{c.number}</p>
              </Link>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-4">Ações rápidas</h2>
          <div className="space-y-2">
            <Link
              to="/clients/new"
              className="block p-3 rounded-md border border-gray-200 hover:bg-gray-50 text-sm text-gray-700"
            >
              + Novo cliente
            </Link>
            <Link
              to="/cases/new"
              className="block p-3 rounded-md border border-gray-200 hover:bg-gray-50 text-sm text-gray-700"
            >
              + Novo processo
            </Link>
            <Link
              to="/clients"
              className="block p-3 rounded-md border border-gray-200 hover:bg-gray-50 text-sm text-gray-700"
            >
              Ver todos os clientes
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}

function StatCard({
  label,
  value,
  icon,
  color,
}: {
  label: string
  value: number
  icon: React.ReactNode
  color: string
}) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-5">
      <div className="flex items-center justify-between mb-2">
        <div className={`p-2 rounded-md ${color}`}>{icon}</div>
      </div>
      <p className="text-2xl font-bold text-gray-900">{value}</p>
      <p className="text-sm text-gray-500">{label}</p>
    </div>
  )
}