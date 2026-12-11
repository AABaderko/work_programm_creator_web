import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { collegeApi } from '@/entities/college/api'
import type { UpdateCollegeProfileRequest } from '@/entities/college/types'

export function useCollegeProfileQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.collegeProfile,
    queryFn: collegeApi.get,
    staleTime: 5 * 60 * 1000,
    enabled,
  })
}

export function useUpdateCollegeProfileMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UpdateCollegeProfileRequest) => collegeApi.update(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.collegeProfile })
    },
  })
}
