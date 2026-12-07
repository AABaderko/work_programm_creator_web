import { apiClient } from '@/api/client'
import type {
  Auditorium,
  AuditoriumGroup,
  AuditoriumGroupListResponse,
  AuditoriumListResponse,
  CreateAuditoriumGroupRequest,
  CreateAuditoriumRequest,
  UpdateAuditoriumGroupRequest,
  UpdateAuditoriumRequest,
} from '@/entities/auditorium/types'
interface AuditoriumParams {
  plan_id: string
  skip?: number
  limit?: number
}
export const auditoriumApi = {
  listGroups: async (params: AuditoriumParams): Promise<AuditoriumGroupListResponse> =>
    (await apiClient.get<AuditoriumGroupListResponse>('/auditorium-groups', { params })).data,
  createGroup: async (payload: CreateAuditoriumGroupRequest): Promise<AuditoriumGroup> =>
    (await apiClient.post<AuditoriumGroup>('/auditorium-groups', payload)).data,
  updateGroup: async (
    id: string,
    payload: UpdateAuditoriumGroupRequest,
  ): Promise<AuditoriumGroup> =>
    (await apiClient.patch<AuditoriumGroup>(`/auditorium-groups/${id}`, payload)).data,
  removeGroup: async (id: string): Promise<void> => {
    await apiClient.delete(`/auditorium-groups/${id}`)
  },
  list: async (params: AuditoriumParams): Promise<AuditoriumListResponse> =>
    (await apiClient.get<AuditoriumListResponse>('/auditoriums', { params })).data,
  create: async (payload: CreateAuditoriumRequest): Promise<Auditorium> =>
    (await apiClient.post<Auditorium>('/auditoriums', payload)).data,
  update: async (id: string, payload: UpdateAuditoriumRequest): Promise<Auditorium> =>
    (await apiClient.patch<Auditorium>(`/auditoriums/${id}`, payload)).data,
  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/auditoriums/${id}`)
  },
}
