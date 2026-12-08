import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '../lib/api'
import { useState } from 'react'

const schema = z.object({
  type: z.enum(['PF', 'PJ']),
  name: z.string().min(3, 'Nome deve ter pelo menos 3 caracteres'),
  trade_name: z.string().optional(),
  document: z.string().min(11, 'Documento inválido'),
  email: z.string().email('E-mail inválido').optional().or(z.literal('')),
  phone: z.string().optional(),
  street: z.string().optional(),
  number: z.string().optional(),
  complement: z.string().optional(),
  neighborhood: z.string().optional(),
  city: z.string().optional(),
  state: z.string().optional(),
  zip_code: z.string().optional(),
  notes: z.string().optional(),
})

type FormData = z.infer<typeof schema>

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
}

export function ClientForm() {
  const { id } = useParams<{ id: string }>()
  const isEditing = !!id
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [serverError, setServerError] = useState('')

  // Carrega o cliente para edição
  const { data: existingClient } = useQuery({
    queryKey: ['client', id],
    queryFn: () => apiFetch<ClientResponse>(`/clients/${id}`),
    enabled: isEditing,
  })

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
    watch,
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    values: existingClient
      ? {
          type: existingClient.type as 'PF' | 'PJ',
          name: existingClient.name,
          trade_name: existingClient.trade_name ?? '',
          document: existingClient.document,
          email: existingClient.email ?? '',
          phone: existingClient.phone ?? '',
          street: existingClient.address?.street ?? '',
          number: existingClient.address?.number ?? '',
          complement: existingClient.address?.complement ?? '',
          neighborhood: existingClient.address?.neighborhood ?? '',
          city: existingClient.address?.city ?? '',
          state: existingClient.address?.state ?? '',
          zip_code: existingClient.address?.zip_code ?? '',
          notes: existingClient.notes ?? '',
        }
      : undefined,
  })

  const clientType = watch('type')

  const mutation = useMutation({
    mutationFn: (data: FormData) => {
      const payload = {
        ...data,
        email: data.email || null,
        trade_name: data.trade_name || null,
        address: data.street
          ? {
              street: data.street,
              number: data.number ?? '',
              complement: data.complement || null,
              neighborhood: data.neighborhood ?? '',
              city: data.city ?? '',
              state: data.state ?? '',
              zip_code: data.zip_code ?? '',
            }
          : null,
      }
      return isEditing
        ? apiFetch(`/clients/${id}`, { method: 'PATCH', body: JSON.stringify(payload) })
        : apiFetch(`/clients`, { method: 'POST', body: JSON.stringify(payload) })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clients'] })
      navigate('/clients')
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
        {isEditing ? 'Editar cliente' : 'Novo cliente'}
      </h1>

      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-lg border border-gray-200 p-6 max-w-3xl space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Tipo *</label>
            <select
              {...register('type')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            >
              <option value="PF">Pessoa Física</option>
              <option value="PJ">Pessoa Jurídica</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {clientType === 'PF' ? 'CPF' : 'CNPJ'} *
            </label>
            <input
              {...register('document')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md font-mono"
              placeholder={clientType === 'PF' ? '000.000.000-00' : '00.000.000/0000-00'}
            />
            {errors.document && <p className="text-sm text-red-600 mt-1">{errors.document.message}</p>}
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Nome *</label>
          <input
            {...register('name')}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
          />
          {errors.name && <p className="text-sm text-red-600 mt-1">{errors.name.message}</p>}
        </div>

        {clientType === 'PJ' && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Nome fantasia</label>
            <input
              {...register('trade_name')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">E-mail</label>
            <input
              type="email"
              {...register('email')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
            {errors.email && <p className="text-sm text-red-600 mt-1">{errors.email.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Telefone</label>
            <input
              {...register('phone')}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
          </div>
        </div>

        <fieldset className="border-t border-gray-200 pt-4">
          <legend className="text-sm font-medium text-gray-700 mb-2">Endereço (opcional)</legend>
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <input
                {...register('street')}
                placeholder="Rua / Avenida"
                className="w-full px-3 py-2 border border-gray-300 rounded-md"
              />
            </div>
            <input
              {...register('number')}
              placeholder="Número"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
            <input
              {...register('complement')}
              placeholder="Complemento"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
            <input
              {...register('neighborhood')}
              placeholder="Bairro"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
            <input
              {...register('city')}
              placeholder="Cidade"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
            <input
              {...register('state')}
              placeholder="UF"
              maxLength={2}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
            <input
              {...register('zip_code')}
              placeholder="CEP"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
          </div>
        </fieldset>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Observações</label>
          <textarea
            {...register('notes')}
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
          />
        </div>

        {serverError && <p className="text-sm text-red-600">{serverError}</p>}

        <div className="flex justify-end gap-2 pt-4 border-t border-gray-200">
          <button
            type="button"
            onClick={() => navigate('/clients')}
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