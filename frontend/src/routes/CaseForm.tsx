import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { useState } from 'react'

const schema = z.object({
  client_id: z.string().uuid('Selecione um cliente'),
  number: z.string().min(1, 'Número obrigatório'),
  title: z.string().min(3, 'Título deve ter pelo menos 3 caracteres'),
  court: z.string().optional(),
  status: z.enum(['active', 'suspended', 'archived', 'won', 'lost']),
  value: z.string().optional(),
  started_at: z.string().min(1, 'Data de início obrigatória'),
  description: z.string().optional(),
})

type FormData = z.infer<typeof schema>

export function CaseForm() {
  const { id } = useParams<{ id: string }>()
  const isEditing = !!id
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [serverError, setServerError] = useState('')

  // Lista de clientes para o select
  const { data: clients } = useQuery({
    queryKey: ['clients'],
    queryFn: () => apiFetch<{ id: string; name: string }[]>('/clients'),
  })

  // Carrega o processo para edição
  const { data: existingCase } = useQuery({
    queryKey: ['case', id],
    queryFn: () => apiFetch(`/cases/${id}`),
    enabled: isEditing,
  })

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    values: existingCase
      ? {
          client_id: (existingCase as any).client_id,
          number: (existingCase as any).number,
          title: (existingCase as any).title,
          court: (existingCase as any).court ?? '',
          status: (existingCase as any).status,
          value: (existingCase as any).value ?? '',
          started_at: (existingCase as any).started_at,
          description: (existingCase as any).description ?? '',
        }
      : undefined,
  })

  const mutation = useMutation({
    mutationFn: (data: FormData) => {
      const payload = {
        ...data,
        court: data.court || null,
        value: data.value || null,
        description: data.description || null,
      }
      return isEditing
        ? apiFetch(`/cases/${id}`, { method: 'PATCH', body: JSON.stringify(payload) })
        : apiFetch(`/cases`, { method: 'POST', body: JSON.stringify(payload) })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['cases'] })
      navigate('/cases')
    },
    onError: (e) => setServerError((e as Error).message),
  })

  const onSubmit = (data: FormData) => {
    setServerError('')
    mutation.mutate(data)
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">
        {isEditing ? 'Editar processo' : 'Novo processo'}
      </h1>

      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-lg border border-gray-200 p-6 max-w-3xl space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Cliente *</label>
          <select
            {...register('client_id')}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
            disabled={isEditing}
          >
            <option value="">Selecione um cliente</option>
            {clients?.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          {errors.client_id && <p className="text-sm text-red-600 mt-1">{errors.client_id.message}</p>}
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Número *</label>
            <input
              {...register('number')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md font-mono"
              placeholder="0000000-00.0000.0.00.0000"
              disabled={isEditing}
            />
            {errors.number && <p className="text-sm text-red-600 mt-1">{errors.number.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Tribunal</label>
            <input
              {...register('court')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
              placeholder="TJSP"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Título *</label>
          <input
            {...register('title')}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
          />
          {errors.title && <p className="text-sm text-red-600 mt-1">{errors.title.message}</p>}
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Status *</label>
            <select
              {...register('status')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            >
              <option value="active">Ativo</option>
              <option value="suspended">Suspenso</option>
              <option value="archived">Arquivado</option>
              <option value="won">Ganho</option>
              <option value="lost">Perdido</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Valor da causa (R$)</label>
            <input
              {...register('value')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
              placeholder="50000.00"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Data de início *</label>
          <input
            type="date"
            {...register('started_at')}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
          />
          {errors.started_at && <p className="text-sm text-red-600 mt-1">{errors.started_at.message}</p>}
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Descrição</label>
          <textarea
            {...register('description')}
            rows={4}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
          />
        </div>

        {serverError && <p className="text-sm text-red-600">{serverError}</p>}

        <div className="flex justify-end gap-2 pt-4 border-t border-gray-200">
          <button
            type="button"
            onClick={() => navigate('/cases')}
            className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-md"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={isSubmitting}
            className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white text-sm font-medium rounded-md disabled:opacity-50"
          >
            {isSubmitting ? 'Salvando...' : 'Salvar'}
          </button>
        </div>
      </form>
    </div>
  )
}