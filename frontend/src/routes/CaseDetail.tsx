import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { ArrowLeft, Pencil, Clock } from 'lucide-react'

interface CaseResponse {
  id: string
  client_id: string
  number: string
  title: string
  court: string | null
  status: string
  value: string | null
  started_at: string
  closed_at: string | null
  description: string | null
  created_at: string
}

interface HistoryResponse {
  id: string
  action: string
  description: string
  changed_by: string
  created_at: string
}

export function CaseDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: caseData, isLoading } = useQuery({
    queryKey: ['case', id],
    queryFn: () => apiFetch<CaseResponse>(`/cases/${id}`),
    enabled: !!id,
  })

  const { data: history } = useQuery({
    queryKey: ['case', id, 'history'],
    queryFn: () => apiFetch<HistoryResponse[]>(`/cases/${id}/history`),
    enabled: !!id,
  })

  if (isLoading) return <div className="text-gray-500">Carregando...</div>
  if (!caseData) return <div className="text-red-600">Processo não encontrado.</div>

  const statusColors: Record<string, string> = {
    active: 'bg-green-100 text-green-700',
    suspended: 'bg-yellow-100 text-yellow-700',
    archived: 'bg-gray-100 text-gray-700',
    won: 'bg-blue-100 text-blue-700',
    lost: 'bg-red-100 text-red-700',
  }

  return (
    <div>
      <button
        onClick={() => navigate('/cases')}
        className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 mb-4"
      >
        <ArrowLeft size={16} /> Voltar
      </button>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{caseData.title}</h1>
          <p className="text-sm text-gray-500 font-mono mt-1">{caseData.number}</p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`px-3 py-1 rounded-full text-sm ${statusColors[caseData.status] ?? 'bg-gray-100 text-gray-700'}`}>
            {caseData.status}
          </span>
          <button
            onClick={() => navigate(`/cases/${caseData.id}/edit`)}
            className="inline-flex items-center gap-2 px-3 py-2 bg-white border border-gray-300 rounded-md text-sm hover:bg-gray-50"
          >
            <Pencil size={16} /> Editar
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6 space-y-3">
          <h2 className="font-semibold text-gray-900 mb-2">Informações</h2>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-gray-500">Tribunal</dt>
              <dd className="font-medium">{caseData.court ?? '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Valor da causa</dt>
              <dd className="font-medium">
                {caseData.value ? `R$ ${Number(caseData.value).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '—'}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Início</dt>
              <dd>{new Date(caseData.started_at).toLocaleDateString('pt-BR')}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Encerramento</dt>
              <dd>{caseData.closed_at ? new Date(caseData.closed_at).toLocaleDateString('pt-BR') : '—'}</dd>
            </div>
          </dl>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-2">Descrição</h2>
          <p className="text-sm text-gray-700 whitespace-pre-wrap">
            {caseData.description || 'Sem descrição.'}
          </p>
        </div>
      </div>

      <div className="mt-6 bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
          <Clock size={18} /> Histórico
        </h2>

        <div className="space-y-3">
          {history?.map((h) => (
            <div key={h.id} className="border-l-2 border-primary-200 pl-4 py-1">
              <div className="flex items-center gap-2 text-sm">
                <span className="font-medium text-gray-900">{h.action}</span>
                <span className="text-gray-400">·</span>
                <span className="text-gray-500">
                  {new Date(h.created_at).toLocaleString('pt-BR')}
                </span>
              </div>
              <p className="text-sm text-gray-600 mt-1">{h.description}</p>
            </div>
          ))}
          {history?.length === 0 && (
            <p className="text-sm text-gray-500">Nenhum histórico registrado.</p>
          )}
        </div>
      </div>
    </div>
  )
}