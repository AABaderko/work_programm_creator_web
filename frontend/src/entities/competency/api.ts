import { apiClient } from '@/api/client'
import type {
  Competency,
  CompetencyListResponse,
  CreateCompetencyRequest,
  UpdateCompetencyRequest,
} from '@/entities/competency/types'

interface CompetencyParams {
  plan_id: string
  skip?: number
  limit?: number
}

export const competencyApi = {
  list: async (params: CompetencyParams): Promise<CompetencyListResponse> =>
    (await apiClient.get<CompetencyListResponse>('/competencies', { params })).data,

  create: async (payload: CreateCompetencyRequest): Promise<Competency> =>
    (await apiClient.post<Competency>('/competencies', payload)).data,

  update: async (id: string, payload: UpdateCompetencyRequest): Promise<Competency> =>
    (await apiClient.patch<Competency>(`/competencies/${id}`, payload)).data,

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/competencies/${id}`)
  },
}
