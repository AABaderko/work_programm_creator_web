import { apiClient } from '@/api/client'
import type {
  CreateEducationalPlanRequest,
  EducationalPlan,
  EducationalPlanListResponse,
  EducationalPlanQuery,
  ImportEducationalPlanRequest,
  UpdateEducationalPlanRequest,
} from '@/entities/educationalPlan/types'

export const educationalPlanApi = {
  list: async (params: EducationalPlanQuery): Promise<EducationalPlanListResponse> =>
    (await apiClient.get<EducationalPlanListResponse>('/educational-plans', { params })).data,
  years: async (): Promise<number[]> =>
    (await apiClient.get<number[]>('/educational-plans/years')).data,

  get: async (planId: string): Promise<EducationalPlan> =>
    (await apiClient.get<EducationalPlan>(`/educational-plans/${planId}`)).data,

  create: async (payload: CreateEducationalPlanRequest): Promise<EducationalPlan> =>
    (await apiClient.post<EducationalPlan>('/educational-plans', payload)).data,

  import: async ({
    file,
    group,
    confirm_update,
  }: ImportEducationalPlanRequest): Promise<EducationalPlan> => {
    const formData = new FormData()
    formData.append('file', file)
    if (group) formData.append('group', group)
    if (confirm_update) formData.append('confirm_update', 'true')
    return (await apiClient.post<EducationalPlan>('/educational-plans/import', formData)).data
  },

  update: async (planId: string, payload: UpdateEducationalPlanRequest): Promise<EducationalPlan> =>
    (await apiClient.patch<EducationalPlan>(`/educational-plans/${planId}`, payload)).data,

  remove: async (planId: string): Promise<void> => {
    await apiClient.delete(`/educational-plans/${planId}`)
  },

  downloadFile: async (planId: string): Promise<Blob> =>
    (
      await apiClient.get<Blob>(`/educational-plans/${planId}/file`, {
        responseType: 'blob',
      })
    ).data,
}
