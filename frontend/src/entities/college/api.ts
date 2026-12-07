import { apiClient } from '@/api/client'
import type { CollegeProfile, UpdateCollegeProfileRequest } from '@/entities/college/types'

export const collegeApi = {
  get: async (): Promise<CollegeProfile> => (await apiClient.get<CollegeProfile>('/college')).data,

  update: async (payload: UpdateCollegeProfileRequest): Promise<CollegeProfile> =>
    (await apiClient.put<CollegeProfile>('/college', payload)).data,
}
