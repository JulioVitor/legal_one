import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../../lib/api'
import { ArrowLeft, Ban, CheckCircle } from 'lucide-react'

interface OrgDetail {
  id: string
  name: string
  slug: string
  status: string
  plan_name: string | null
  plan_code: string | null
  subscription_status: string | null
  trial_ends_at: string | null
  current_period_end: string | null
  storage_used_bytes: number
  users_count: number
}

export function PlatformOrganizationDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: org, isLoading } = useQuery({
    queryKey: ['platform', 'organization', id],
    queryFn: () => apiFetch<OrgDetail>(`/platform/organizations/${id}`),
    enabled: !!id,
  })

  if (isLoading) return <div className="text-gray-500">Carregando...</div>
  if (!org) return <div className="text-red-600">Organização não encontrada.</div>

  return (
    <div>
      <button
        onClick={() => navigate('/platform/organizations')}
        className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 mb-4"
      >
        <ArrowLeft size={16} /> Voltar
      </button>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{org.name}</h1>
          <p className="text-sm text-gray-500">{org.slug}</p>
        </div>
        {org.status === 'active' ? (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm bg-green-100 text-green-700">
            <CheckCircle size={14} /> Ativa
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm bg-red-100 text-red-700">
            <Ban size={14} /> Suspensa
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-4">Assinatura</h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-gray-500">Plano</dt>
              <dd className="font-medium">{org.plan_name ?? '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Status</dt>
              <dd className="font-medium">{org.subscription_status ?? '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Trial até</dt>
              <dd>{org.trial_ends_at ? new Date(org.trial_ends_at).toLocaleDateString('pt-BR') : '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Período atual até</dt>
              <dd>
                {org.current_period_end
                  ? new Date(org.current_period_end).toLocaleDateString('pt-BR')
                  : '—'}
              </dd>
            </div>
          </dl>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-4">Uso</h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-gray-500">Usuários ativos</dt>
              <dd className="font-medium">{org.users_count}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Armazenamento</dt>
              <dd>{(org.storage_used_bytes / 1024 / 1024).toFixed(2)} MB</dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  )
}