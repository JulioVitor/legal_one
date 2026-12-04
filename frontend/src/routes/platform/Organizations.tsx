import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '../../lib/api'
import { Link } from 'react-router-dom'
import { Search, Ban, CheckCircle, ChevronRight } from 'lucide-react'

interface OrgItem {
  id: string
  name: string
  slug: string
  status: string
  plan_name: string | null
  subscription_status: string | null
  trial_ends_at: string | null
  users_count: number
}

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

export function PlatformOrganizations() {
  const [search, setSearch] = useState('')
  const queryClient = useQueryClient()

  const { data: orgs, isLoading } = useQuery({
    queryKey: ['platform', 'organizations'],
    queryFn: () => apiFetch<OrgItem[]>('/platform/organizations'),
  })

  const suspendMutation = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      apiFetch(`/platform/organizations/${id}/suspend`, {
        method: 'POST',
        body: JSON.stringify({ reason }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platform', 'organizations'] })
    },
  })

  const reactivateMutation = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      apiFetch(`/platform/organizations/${id}/reactivate`, {
        method: 'POST',
        body: JSON.stringify({ reason }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platform', 'organizations'] })
    },
  })

  const handleSuspend = async (id: string) => {
    const reason = prompt('Motivo da suspensão:')
    if (reason) {
      await suspendMutation.mutateAsync({ id, reason })
    }
  }

  const handleReactivate = async (id: string) => {
    const reason = prompt('Motivo da reativação:')
    if (reason) {
      await reactivateMutation.mutateAsync({ id, reason })
    }
  }

  if (isLoading) {
    return <div className="text-gray-500">Carregando...</div>
  }

  const filtered = (orgs ?? []).filter(
    (o) =>
      o.name.toLowerCase().includes(search.toLowerCase()) ||
      o.slug.toLowerCase().includes(search.toLowerCase()),
  )

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Organizações</h1>
        <div className="relative">
          <Search className="absolute left-3 top-2.5 text-gray-400" size={18} />
          <input
            type="text"
            placeholder="Buscar por nome ou slug..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 w-72"
          />
        </div>
      </div>

      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Escritório</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Status</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Plano</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Assinatura</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Usuários</th>
              <th className="text-right px-4 py-3 text-sm font-medium text-gray-600">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {filtered.map((org) => (
              <tr key={org.id} className="hover:bg-gray-50">
                <td className="px-4 py-3">
                  <div className="font-medium text-gray-900">{org.name}</div>
                  <div className="text-sm text-gray-500">{org.slug}</div>
                </td>
                <td className="px-4 py-3">
                  {org.status === 'active' ? (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-green-100 text-green-700">
                      Ativa
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-red-100 text-red-700">
                      Suspensa
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 text-sm">{org.plan_name ?? '—'}</td>
                <td className="px-4 py-3 text-sm">{org.subscription_status ?? '—'}</td>
                <td className="px-4 py-3 text-sm">{org.users_count}</td>
                <td className="px-4 py-3 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <Link
                      to={`/platform/organizations/${org.id}`}
                      className="p-1.5 rounded hover:bg-gray-100 text-gray-600"
                      title="Ver detalhes"
                    >
                      <ChevronRight size={16} />
                    </Link>
                    {org.status === 'active' ? (
                      <button
                        onClick={() => handleSuspend(org.id)}
                        className="p-1.5 rounded hover:bg-red-50 text-red-600"
                        title="Suspender"
                      >
                        <Ban size={16} />
                      </button>
                    ) : (
                      <button
                        onClick={() => handleReactivate(org.id)}
                        className="p-1.5 rounded hover:bg-green-50 text-green-600"
                        title="Reativar"
                      >
                        <CheckCircle size={16} />
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                  Nenhuma organização encontrada.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}