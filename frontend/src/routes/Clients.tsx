import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { Link } from 'react-router-dom'
import { Plus, Search, Eye, Pencil } from 'lucide-react'

interface ClientItem {
  id: string
  type: string
  name: string
  trade_name: string | null
  document: string
  email: string | null
  phone: string | null
  status: string
  created_at: string
}

export function Clients() {
  const [search, setSearch] = useState('')
  const queryClient = useQueryClient()

  const { data: clients, isLoading } = useQuery({
    queryKey: ['clients'],
    queryFn: () => apiFetch<ClientItem[]>('/clients'),
  })

  const filtered = (clients ?? []).filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.document.includes(search),
  )

  if (isLoading) {
    return <div className="text-gray-500">Carregando...</div>
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Clientes</h1>
        <Link
          to="/clients/new"
          className="inline-flex items-center gap-2 bg-primary-600 hover:bg-primary-700 text-white px-4 py-2 rounded-md text-sm font-medium"
        >
          <Plus size={18} /> Novo cliente
        </Link>
      </div>

      <div className="mb-4 relative">
        <Search className="absolute left-3 top-2.5 text-gray-400" size={18} />
        <input
          type="text"
          placeholder="Buscar por nome ou documento..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 w-full max-w-md"
        />
      </div>

      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Nome</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Tipo</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Documento</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Contato</th>
              <th className="text-left px-4 py-3 text-sm font-medium text-gray-600">Status</th>
              <th className="text-right px-4 py-3 text-sm font-medium text-gray-600">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {filtered.map((client) => (
              <tr key={client.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-sm font-medium text-gray-900">{client.name}</td>
                <td className="px-4 py-3 text-sm">
                  <span className={client.type === 'PF' ? 'text-blue-600' : 'text-purple-600'}>
                    {client.type}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm font-mono">{client.document}</td>
                <td className="px-4 py-3 text-sm text-gray-600">
                  {client.email ?? client.phone ?? '—'}
                </td>
                <td className="px-4 py-3 text-sm">
                  {client.status === 'active' ? (
                    <span className="text-green-700 bg-green-100 px-2 py-0.5 rounded-full text-xs">Ativo</span>
                  ) : (
                    <span className="text-gray-600 bg-gray-100 px-2 py-0.5 rounded-full text-xs">Inativo</span>
                  )}
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <Link
                      to={`/clients/${client.id}`}
                      className="p-1.5 rounded hover:bg-gray-100 text-gray-600"
                      title="Ver detalhes"
                    >
                      <Eye size={16} />
                    </Link>
                    <Link
                      to={`/clients/${client.id}/edit`}
                      className="p-1.5 rounded hover:bg-gray-100 text-gray-600"
                      title="Editar"
                    >
                      <Pencil size={16} />
                    </Link>
                  </div>
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                  Nenhum cliente encontrado.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}