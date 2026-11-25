import { apiClient } from '@/api/client'
import type {
  CreatePlanSectionRequest,
  PlanSection,
  PlanSectionListResponse,
  UpdatePlanSectionRequest,
} from '@/entities/planSection/types'

interface PlanSectionParams {
  plan_id: string
  skip?: number
  limit?: number
}

export const planSectionApi = {
  list: async (params: PlanSectionParams): Promise<PlanSectionListResponse> =>
    (await apiClient.get<PlanSectionListResponse>('/plan-sections', { params })).data,

  create: async (payload: CreatePlanSectionRequest): Promise<PlanSection> =>
    (await apiClient.post<PlanSection>('/plan-sections', payload)).data,

  update: async (id: string, payload: UpdatePlanSectionRequest): Promise<PlanSection> =>
    (await apiClient.patch<PlanSection>(`/plan-sections/${id}`, payload)).data,

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/plan-sections/${id}`)
  },
}
