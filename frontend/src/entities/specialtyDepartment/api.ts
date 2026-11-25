import { apiClient } from '@/api/client'
import type {
  SpecialtyDepartment,
  SpecialtyDepartmentListResponse,
  UpdateSpecialtyDepartmentRequest,
} from '@/entities/specialtyDepartment/types'

export const specialtyDepartmentApi = {
  list: async (): Promise<SpecialtyDepartmentListResponse> =>
    (await apiClient.get<SpecialtyDepartmentListResponse>('/specialty-departments')).data,
  assign: async (
    specialtyId: string,
    payload: UpdateSpecialtyDepartmentRequest,
  ): Promise<SpecialtyDepartment> =>
    (await apiClient.patch<SpecialtyDepartment>(`/specialty-departments/${specialtyId}`, payload))
      .data,
}
