import { apiClient } from '@/api/client'
import type { CreateCmkRequest, Cmk, UpdateCmkRequest } from '@/entities/cmk/types'

export const cmkApi = {
  list: async (): Promise<Cmk[]> => (await apiClient.get<Cmk[]>('/cmks')).data,
  create: async (payload: CreateCmkRequest): Promise<Cmk> =>
    (await apiClient.post<Cmk>('/cmks', payload)).data,
  update: async (id: string, payload: UpdateCmkRequest): Promise<Cmk> =>
    (await apiClient.patch<Cmk>(`/cmks/${id}`, payload)).data,
  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/cmks/${id}`)
  },
}
