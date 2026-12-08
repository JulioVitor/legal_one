import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { ArrowLeft, Mail, Phone, MapPin, Pencil, Trash2, Plus } from 'lucide-react'
import { useState } from 'react'

interface ClientResponse {
  id: string
  type: string
  name: string
  trade_name: string | null
  document: string
  email: string | null
  phone: string | null
  address: {
    street: string
    number: string
    complement: string | null
    neighborhood: string
    city: string
    state: string
    zip_code: string
  } | null
  notes: string | null
  status: string
  created_at: string
}

interface InteractionResponse {
  id: string
  type: string
  subject: string
  notes: string | null
  occurred_at: string
  created_at: string
}

export function ClientDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showNewInteraction, setShowNewInteraction] = useState(false)
  const [subject, setSubject] = useState('')
  const [notes, setNotes] = useState('')
  const [type, setType] = useState('call')

  const { data: client, isLoading } = useQuery({
    queryKey: ['client', id],
    queryFn: () => apiFetch<ClientResponse>(`/clients/${id}`),
    enabled: !!id,
  })

  const { data: interactions } = useQuery({
    queryKey: ['client', id, 'interactions'],
    queryFn: () => apiFetch<InteractionResponse[]>(`/clients/${id}/interactions`),
    enabled: !!id,
  })

  const newInteraction = useMutation({
    mutationFn: (data: { type: string; subject: string; notes: string }) =>
      apiFetch(`/clients/${id}/interactions`, {
        method: 'POST',
        body: JSON.stringify({
          ...data,
          occurred_at: new Date().toISOString(),
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['client', id, 'interactions'] })
      setShowNewInteraction(false)
      setSubject('')
      setNotes('')
    },
  })

  if (isLoading) return <div className="text-gray-500">Carregando...</div>
  if (!client) return <div className="text-red-600">Cliente não encontrado.</div>

  return (
    <div>
      <button
        onClick={() => navigate('/clients')}
        className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 mb-4"
      >
        <ArrowLeft size={16} /> Voltar
      </button>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{client.name}</h1>
          {client.trade_name && (
            <p className="text-sm text-gray-500">{client.trade_name}</p>
          )}
          <div className="flex items-center gap-4 mt-2 text-sm text-gray-600">
            <span className="font-mono">{client.type === 'PF' ? 'CPF' : 'CNPJ'}: {client.document}</span>
            <span className={client.status === 'active' ? 'text-green-700' : 'text-red-700'}>
              {client.status === 'active' ? '● Ativo' : '● Inativo'}
            </span>
          </div>
        </div>
        <Link
          to={`/clients/${client.id}/edit`}
          className="inline-flex items-center gap-2 px-3 py-2 bg-white border border-gray-300 rounded-md text-sm hover:bg-gray-50"
        >
          <Pencil size={16} /> Editar
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6 space-y-3">
          <h2 className="font-semibold text-gray-900 mb-2">Contato</h2>
          {client.email && (
            <p className="flex items-center gap-2 text-sm text-gray-700">
              <Mail size={16} className="text-gray-400" /> {client.email}
            </p>
          )}
          {client.phone && (
            <p className="flex items-center gap-2 text-sm text-gray-700">
              <Phone size={16} className="text-gray-400" /> {client.phone}
            </p>
          )}
          {client.address && (
            <p className="flex items-start gap-2 text-sm text-gray-700">
              <MapPin size={16} className="text-gray-400 mt-0.5" />
              <span>
                {client.address.street}, {client.address.number}
                {client.address.complement && ` - ${client.address.complement}`}
                <br />
                {client.address.neighborhood}, {client.address.city} - {client.address.state}
                <br />
                CEP: {client.address.zip_code}
              </span>
            </p>
          )}
          {!client.email && !client.phone && !client.address && (
            <p className="text-sm text-gray-500">Nenhum contato cadastrado.</p>
          )}
        </div>

        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-2">Observações</h2>
          <p className="text-sm text-gray-700 whitespace-pre-wrap">
            {client.notes || 'Nenhuma observação.'}
          </p>
        </div>
      </div>

      <div className="mt-6 bg-white rounded-lg border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-gray-900">Interações</h2>
          <button
            onClick={() => setShowNewInteraction(true)}
            className="inline-flex items-center gap-2 text-sm text-primary-600 hover:text-primary-700"
          >
            <Plus size={16} /> Nova interação
          </button>
        </div>

        {showNewInteraction && (
          <div className="mb-4 p-4 border border-gray-200 rounded-md bg-gray-50">
            <div className="grid grid-cols-2 gap-3 mb-3">
              <select
                value={type}
                onChange={(e) => setType(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md text-sm"
              >
                <option value="call">Ligação</option>
                <option value="email">E-mail</option>
                <option value="meeting">Reunião</option>
                <option value="whatsapp">WhatsApp</option>
                <option value="other">Outro</option>
              </select>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Assunto"
                className="px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Observações..."
              rows={2}
              className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm mb-2"
            />
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setShowNewInteraction(false)}
                className="px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100 rounded-md"
              >
                Cancelar
              </button>
              <button
                onClick={() => newInteraction.mutate({ type, subject, notes })}
                disabled={!subject || newInteraction.isPending}
                className="px-3 py-1.5 bg-primary-600 text-white text-sm rounded-md disabled:opacity-50"
              >
                Salvar
              </button>
            </div>
          </div>
        )}

        <div className="space-y-3">
          {interactions?.map((i) => (
            <div key={i.id} className="border-l-2 border-primary-200 pl-4 py-1">
              <div className="flex items-center gap-2 text-sm">
                <span className="font-medium text-gray-900">{i.subject}</span>
                <span className="text-gray-400">·</span>
                <span className="text-gray-500">{i.type}</span>
                <span className="text-gray-400">·</span>
                <span className="text-gray-500">
                  {new Date(i.occurred_at).toLocaleString('pt-BR')}
                </span>
              </div>
              {i.notes && <p className="text-sm text-gray-600 mt-1">{i.notes}</p>}
            </div>
          ))}
          {interactions?.length === 0 && (
            <p className="text-sm text-gray-500">Nenhuma interação registrada.</p>
          )}
        </div>
      </div>
    </div>
  )
}