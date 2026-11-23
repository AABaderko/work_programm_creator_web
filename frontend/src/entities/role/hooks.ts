import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { roleApi } from '@/entities/role/api'

export function useRolesQuery() {
  return useQuery({
    queryKey: queryKeys.roles,
    queryFn: roleApi.list,
    staleTime: 5 * 60 * 1000,
  })
}

export function usePermissionsQuery() {
  return useQuery({
    queryKey: [...queryKeys.roles, 'permissions'] as const,
    queryFn: roleApi.permissions,
    staleTime: 5 * 60 * 1000,
  })
}
