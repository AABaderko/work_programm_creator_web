import { apiClient } from '@/api/client'
import type {
  BaseSection,
  CreateBaseSectionRequest,
  UpdateBaseSectionRequest,
} from '@/entities/baseSection/types'

export const baseSectionApi = {
  list: async (): Promise<BaseSection[]> =>
    (await apiClient.get<BaseSection[]>('/base-sections')).data,

  create: async (payload: CreateBaseSectionRequest): Promise<BaseSection> =>
    (await apiClient.post<BaseSection>('/base-sections', payload)).data,

  update: async (id: number, payload: UpdateBaseSectionRequest): Promise<BaseSection> =>
    (await apiClient.patch<BaseSection>(`/base-sections/${id}`, payload)).data,

  remove: async (id: number): Promise<void> => {
    await apiClient.delete(`/base-sections/${id}`)
  },
}
