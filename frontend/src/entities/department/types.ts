import type { UserShort } from '@/entities/user/types'

/** Отделение. Заведующий отделением — пользователь, может быть не назначен. */
export interface Department {
  id: string
  code: string
  name: string
  head: UserShort | null
  is_system: boolean
}

export interface CreateDepartmentRequest {
  code: string
  name: string
  head_id?: string | null
}

export interface UpdateDepartmentRequest {
  code?: string
  name?: string
  head_id?: string | null
}
