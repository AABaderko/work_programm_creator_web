import { apiClient } from '@/api/client'
import type {
  CreatePracticeCompetencyRequest,
  CreatePracticeRequest,
  CreatePracticeSemesterRequest,
  Practice,
  PracticeCompetency,
  PracticeListResponse,
  PracticeSemester,
  UpdatePracticeCompetencyRequest,
  UpdatePracticeRequest,
  UpdatePracticeSemesterRequest,
} from '@/entities/practice/types'

interface ParentParams {
  practice_id: string
  skip?: number
  limit?: number
}

export const practiceApi = {
  list: async (planId: string): Promise<PracticeListResponse<Practice>> =>
    (
      await apiClient.get<PracticeListResponse<Practice>>('/practices', {
        params: { plan_id: planId, limit: 1000 },
      })
    ).data,

  create: async (payload: CreatePracticeRequest): Promise<Practice> =>
    (await apiClient.post<Practice>('/practices', payload)).data,

  update: async (id: string, payload: UpdatePracticeRequest): Promise<Practice> =>
    (await apiClient.patch<Practice>(`/practices/${id}`, payload)).data,

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/practices/${id}`)
  },

  listSemesters: async (params: ParentParams): Promise<PracticeListResponse<PracticeSemester>> =>
    (
      await apiClient.get<PracticeListResponse<PracticeSemester>>('/practice-semesters', {
        params: { ...params, limit: params.limit ?? 100 },
      })
    ).data,

  createSemester: async (payload: CreatePracticeSemesterRequest): Promise<PracticeSemester> =>
    (await apiClient.post<PracticeSemester>('/practice-semesters', payload)).data,

  updateSemester: async (
    id: string,
    payload: UpdatePracticeSemesterRequest,
  ): Promise<PracticeSemester> =>
    (await apiClient.patch<PracticeSemester>(`/practice-semesters/${id}`, payload)).data,

  removeSemester: async (id: string): Promise<void> => {
    await apiClient.delete(`/practice-semesters/${id}`)
  },

  listCompetencies: async (
    params: ParentParams,
  ): Promise<PracticeListResponse<PracticeCompetency>> =>
    (
      await apiClient.get<PracticeListResponse<PracticeCompetency>>('/practice-competencies', {
        params: { ...params, limit: params.limit ?? 500 },
      })
    ).data,

  createCompetency: async (payload: CreatePracticeCompetencyRequest): Promise<PracticeCompetency> =>
    (await apiClient.post<PracticeCompetency>('/practice-competencies', payload)).data,

  updateCompetency: async (
    id: string,
    payload: UpdatePracticeCompetencyRequest,
  ): Promise<PracticeCompetency> =>
    (await apiClient.patch<PracticeCompetency>(`/practice-competencies/${id}`, payload)).data,

  removeCompetency: async (id: string): Promise<void> => {
    await apiClient.delete(`/practice-competencies/${id}`)
  },
}
