import type { Role } from '@/entities/role/types'

export interface User {
  id: string
  login: string
  email: string
  is_active: boolean
  is_superuser: boolean
  is_verified: boolean
  role: Role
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
  email: string
  password: string
  role_id: string
  is_active?: boolean
}

export interface UpdateUserRequest {
  login?: string
  email?: string
  password?: string
  role_id?: string
  is_active?: boolean
}
