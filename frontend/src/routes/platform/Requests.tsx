import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '../../lib/api'
import { Check, X } from 'lucide-react'

interface RequestItem {
  id: string
  organization_name: string
  plan_name: string
  status: string
  requested_at: string
  admin_notes: string | null
}

export function PlatformRequests() {
  const queryClient = useQueryClient()

  const { data: requests, isLoading } = useQuery({
    queryKey: ['platform', 'requests'],
    queryFn: () => apiFetch<RequestItem[]>('/platform/subscription-requests'),
  })

  const approveMutation = useMutation({
    mutationFn: ({ id, periodEnd }: { id: string; periodEnd: string }) =>
      apiFetch(`/platform/subscription-requests/${id}/approve`, {
        method: 'POST',
        body: JSON.stringify({ current_period_end: periodEnd }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platform', 'requests'] })
      queryClient.invalidateQueries({ queryKey: ['platform', 'organizations'] })
    },
  })

  const rejectMutation = useMutation({
    mutationFn: ({ id, notes }: { id: string; notes: string }) =>
      apiFetch(`/platform/subscription-requests/${id}/reject`, {
        method: 'POST',
        body: JSON.stringify({ admin_notes: notes }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['platform', 'requests'] })
    },
  })

  const handleApprove = async (id: string) => {
    const dateStr = prompt('Data de término do período (AAAA-MM-DD):', '2027-01-04')
    if (dateStr) {
      await approveMutation.mutateAsync({
        id,
        periodEnd: new Date(dateStr).toISOString(),
      })
    }
  }

  const handleReject = async (id: string) => {
    const notes = prompt('Motivo da rejeição:')
    if (notes) {
      await rejectMutation.mutateAsync({ id, notes })
    }
  }

  if (isLoading) return <div className="text-gray-500">Carregando...</div>

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Solicitações de Contratação</h1>

      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Escritório</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Plano</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Status</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Solicitado em</th>
              <th className="text-right px-4 py-3 text-sm font-medium text-gray-600">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {requests?.map((req) => (
              <tr key={req.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-sm font-medium">{req.organization_name}</td>
                <td className="px-4 py-3 text-sm">{req.plan_name}</td>
                <td className="px-4 py-3 text-sm">
                  <span
                    className={
                      req.status === 'pending'
                        ? 'text-yellow-700 bg-yellow-100 px-2 py-0.5 rounded-full text-xs'
                        : 'text-gray-600 bg-gray-100 px-2 py-0.5 rounded-full text-xs'
                    }
                  >
                    {req.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm">
                  {new Date(req.requested_at).toLocaleString('pt-BR')}
                </td>
                <td className="px-4 py-3 text-right">
                  {req.status === 'pending' && (
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => handleApprove(req.id)}
                        className="p-1.5 rounded hover:bg-green-50 text-green-600"
                        title="Aprovar"
                      >
                        <Check size={16} />
                      </button>
                      <button
                        onClick={() => handleReject(req.id)}
                        className="p-1.5 rounded hover:bg-red-50 text-red-600"
                        title="Rejeitar"
                      >
                        <X size={16} />
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
            {requests?.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-gray-500">
                  Nenhuma solicitação pendente.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}