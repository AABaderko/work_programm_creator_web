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
  /** Краткая запись ФИО: «Фамилия И.О.». */
  short_name: string
}

export interface User {
  id: string
  login: string
  email: string
  last_name: string
  first_name: string | null
  patronymic: string | null
  /** Полная запись: «Фамилия Имя Отчество». */
  full_name: string
  /** Краткая запись для интерфейса: «Фамилия И.О.». */
  short_name: string
  /** Формат рабочей программы: «И.О. Фамилия». */
  doc_name: string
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
  last_name: string
  first_name: string
  patronymic?: string | null
  email: string
  password: string
  role_id: string
  position_id?: string | null
  cmk_id?: string | null
  is_active?: boolean
}

export interface UpdateUserRequest {
  login?: string
  last_name?: string
  first_name?: string
  patronymic?: string | null
  email?: string
  password?: string
  role_id?: string
  position_id?: string | null
  cmk_id?: string | null
  is_active?: boolean
}
