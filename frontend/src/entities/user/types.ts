import type { Cmk } from '@/entities/cmk/types'
import type { Position } from '@/entities/position/types'
import type { Role } from '@/entities/role/types'

/** Запрос на смену собственного пароля. */
export interface ChangePasswordRequest {
  current_password: string
  new_password: string
}

/** Краткое представление пользователя для ссылок (председатель ЦМК, заведующий отделением). */
export interface UserShort {
  id: string
  login: string
  full_name: string
}

export interface User {
  id: string
  login: string
  email: string
  full_name: string
  is_active: boolean
  is_superuser: boolean
  is_verified: boolean
  role: Role
  position: Position | null
  cmk: Cmk | null
  created_at: string
  updated_at: string
}

export interface UserListResponse {
  items: User[]
  total: number
}

export interface UserQuery {
  search?: string
  role_id?: string
  skip?: number
  limit?: number
}

export interface CreateUserRequest {
  login: string
  full_name: string
  email: string
  password: string
  role_id: string
  position_id?: string | null
  cmk_id?: string | null
  is_active?: boolean
}

export interface UpdateUserRequest {
  login?: string
  full_name?: string
  email?: string
  password?: string
  role_id?: string
  position_id?: string | null
  cmk_id?: string | null
  is_active?: boolean
}
