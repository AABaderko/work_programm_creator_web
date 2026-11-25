import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { specialtyDepartmentApi } from '@/entities/specialtyDepartment/api'
import type { UpdateSpecialtyDepartmentRequest } from '@/entities/specialtyDepartment/types'

export function useSpecialtyDepartmentsQuery() {
  return useQuery({
    queryKey: queryKeys.specialtyDepartments,
    queryFn: specialtyDepartmentApi.list,
  })
}

export function useAssignSpecialtyDepartmentMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateSpecialtyDepartmentRequest }) =>
      specialtyDepartmentApi.assign(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.specialtyDepartments })
    },
  })
}
