/** Роль и право доступа (совпадает с RoleRead / PermissionRead API). */
export interface Role {
  id: string
  code: string
  name: string
  description: string | null
  permissions: string[]
  is_system: boolean
}

export interface PermissionInfo {
  code: string
  description: string
}
