import { apiClient } from '@/api/client'
import type { PermissionInfo, Role } from '@/entities/role/types'

export const roleApi = {
  list: async (): Promise<Role[]> => (await apiClient.get<Role[]>('/roles')).data,
  permissions: async (): Promise<PermissionInfo[]> =>
    (await apiClient.get<PermissionInfo[]>('/permissions')).data,
}
