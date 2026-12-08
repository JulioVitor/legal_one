import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { Link } from 'react-router-dom'
import { Plus, Search, Eye } from 'lucide-react'

interface CaseItem {
  id: string
  client_id: string
  number: string
  title: string
  court: string | null
  status: string
  value: string | null
  started_at: string
  closed_at: string | null
}

export function Cases() {
  const [search, setSearch] = useState('')

  const { data: cases, isLoading } = useQuery({
    queryKey: ['cases'],
    queryFn: () => apiFetch<CaseItem[]>('/cases'),
  })

  const filtered = (cases ?? []).filter(
    (c) =>
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      c.number.includes(search),
  )

  if (isLoading) {
    return <div className="text-gray-500">Carregando...</div>
  }

  const statusColors: Record<string, string> = {
    active: 'bg-green-100 text-green-700',
    suspended: 'bg-yellow-100 text-yellow-700',
    archived: 'bg-gray-100 text-gray-700',
    won: 'bg-blue-100 text-blue-700',
    lost: 'bg-red-100 text-red-700',
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Processos</h1>
        <Link
          to="/cases/new"
          className="inline-flex items-center gap-2 bg-primary-600 hover:bg-primary-700 text-white px-4 py-2 rounded-md text-sm font-medium"
        >
          <Plus size={18} /> Novo processo
        </Link>
      </div>

      <div className="mb-4 relative">
        <Search className="absolute left-3 top-2.5 text-gray-400" size={18} />
        <input
          type="text"
          placeholder="Buscar por título ou número..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 w-full max-w-md"
        />
      </div>

      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Número</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Título</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Tribunal</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Status</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Valor</th>
              <th className="text-right px-4 py-3 text-sm font-medium text-gray-600">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {filtered.map((c) => (
              <tr key={c.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-sm font-mono">{c.number}</td>
                <td className="px-4 py-3 text-sm font-medium text-gray-900">{c.title}</td>
                <td className="px-4 py-3 text-sm text-gray-600">{c.court ?? '—'}</td>
                <td className="px-4 py-3 text-sm">
                  <span className={`px-2 py-0.5 rounded-full text-xs ${statusColors[c.status] ?? 'bg-gray-100 text-gray-700'}`}>
                    {c.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm">
                  {c.value ? `R$ ${Number(c.value).toLocaleString('pt-BR', { minimumFractionDigits: 2 })}` : '—'}
                </td>
                <td className="px-4 py-3 text-right">
                  <Link
                    to={`/cases/${c.id}`}
                    className="p-1.5 rounded hover:bg-gray-100 text-gray-600 inline-flex"
                    title="Ver detalhes"
                  >
                    <Eye size={16} />
                  </Link>
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                  Nenhum processo encontrado.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}