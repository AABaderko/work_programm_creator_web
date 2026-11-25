import { apiClient } from '@/api/client'
import type {
  CreateDisciplineCompetencyRequest,
  CreateDisciplineControlRequest,
  CreateDisciplineRequest,
  CreateDisciplineSemesterRequest,
  Discipline,
  DisciplineCompetency,
  DisciplineControl,
  DisciplineListResponse,
  DisciplineSemester,
  UpdateDisciplineCompetencyRequest,
  UpdateDisciplineControlRequest,
  UpdateDisciplineRequest,
  UpdateDisciplineSemesterRequest,
} from '@/entities/discipline/types'

interface ParentParams {
  discipline_id: string
  skip?: number
  limit?: number
}

export const disciplineApi = {
  list: async (planId: string): Promise<DisciplineListResponse<Discipline>> =>
    (
      await apiClient.get<DisciplineListResponse<Discipline>>('/disciplines', {
        params: { plan_id: planId, limit: 1000 },
      })
    ).data,

  create: async (payload: CreateDisciplineRequest): Promise<Discipline> =>
    (await apiClient.post<Discipline>('/disciplines', payload)).data,

  update: async (id: string, payload: UpdateDisciplineRequest): Promise<Discipline> =>
    (await apiClient.patch<Discipline>(`/disciplines/${id}`, payload)).data,

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/disciplines/${id}`)
  },

  listSemesters: async (
    params: ParentParams,
  ): Promise<DisciplineListResponse<DisciplineSemester>> =>
    (
      await apiClient.get<DisciplineListResponse<DisciplineSemester>>('/discipline-semesters', {
        params: { ...params, limit: params.limit ?? 100 },
      })
    ).data,

  createSemester: async (payload: CreateDisciplineSemesterRequest): Promise<DisciplineSemester> =>
    (await apiClient.post<DisciplineSemester>('/discipline-semesters', payload)).data,

  updateSemester: async (
    id: string,
    payload: UpdateDisciplineSemesterRequest,
  ): Promise<DisciplineSemester> =>
    (await apiClient.patch<DisciplineSemester>(`/discipline-semesters/${id}`, payload)).data,

  removeSemester: async (id: string): Promise<void> => {
    await apiClient.delete(`/discipline-semesters/${id}`)
  },

  listControls: async (params: ParentParams): Promise<DisciplineListResponse<DisciplineControl>> =>
    (
      await apiClient.get<DisciplineListResponse<DisciplineControl>>('/discipline-controls', {
        params: { ...params, limit: params.limit ?? 500 },
      })
    ).data,

  createControl: async (payload: CreateDisciplineControlRequest): Promise<DisciplineControl> =>
    (await apiClient.post<DisciplineControl>('/discipline-controls', payload)).data,

  updateControl: async (
    id: string,
    payload: UpdateDisciplineControlRequest,
  ): Promise<DisciplineControl> =>
    (await apiClient.patch<DisciplineControl>(`/discipline-controls/${id}`, payload)).data,

  removeControl: async (id: string): Promise<void> => {
    await apiClient.delete(`/discipline-controls/${id}`)
  },

  listCompetencies: async (
    params: ParentParams,
  ): Promise<DisciplineListResponse<DisciplineCompetency>> =>
    (
      await apiClient.get<DisciplineListResponse<DisciplineCompetency>>(
        '/discipline-competencies',
        { params: { ...params, limit: params.limit ?? 500 } },
      )
    ).data,

  createCompetency: async (
    payload: CreateDisciplineCompetencyRequest,
  ): Promise<DisciplineCompetency> =>
    (await apiClient.post<DisciplineCompetency>('/discipline-competencies', payload)).data,

  updateCompetency: async (
    id: string,
    payload: UpdateDisciplineCompetencyRequest,
  ): Promise<DisciplineCompetency> =>
    (await apiClient.patch<DisciplineCompetency>(`/discipline-competencies/${id}`, payload)).data,

  removeCompetency: async (id: string): Promise<void> => {
    await apiClient.delete(`/discipline-competencies/${id}`)
  },
}
