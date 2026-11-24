import { apiClient } from '@/api/client'
import type {
  CreatePositionRequest,
  Position,
  UpdatePositionRequest,
} from '@/entities/position/types'

export const positionApi = {
  list: async (): Promise<Position[]> => (await apiClient.get<Position[]>('/positions')).data,
  create: async (payload: CreatePositionRequest): Promise<Position> =>
    (await apiClient.post<Position>('/positions', payload)).data,
  update: async (id: string, payload: UpdatePositionRequest): Promise<Position> =>
    (await apiClient.patch<Position>(`/positions/${id}`, payload)).data,
  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/positions/${id}`)
  },
}
