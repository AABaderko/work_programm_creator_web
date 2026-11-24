import { apiClient } from '@/api/client'
import type {
  CreateDepartmentRequest,
  Department,
  UpdateDepartmentRequest,
} from '@/entities/department/types'

export const departmentApi = {
  list: async (): Promise<Department[]> => (await apiClient.get<Department[]>('/departments')).data,
  create: async (payload: CreateDepartmentRequest): Promise<Department> =>
    (await apiClient.post<Department>('/departments', payload)).data,
  update: async (id: string, payload: UpdateDepartmentRequest): Promise<Department> =>
    (await apiClient.patch<Department>(`/departments/${id}`, payload)).data,
  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/departments/${id}`)
  },
}
