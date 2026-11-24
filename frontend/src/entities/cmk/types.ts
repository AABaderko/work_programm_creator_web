import type { Department } from '@/entities/department/types'
import type { UserShort } from '@/entities/user/types'

/** Цикловая методическая комиссия (ЦМК). */
export interface Cmk {
  id: string
  code: string
  name: string
  chair: UserShort | null
  department: Department | null
  is_system: boolean
}

export interface CreateCmkRequest {
  code: string
  name: string
  chair_id?: string | null
  department_id?: string | null
}

export interface UpdateCmkRequest {
  code?: string
  name?: string
  chair_id?: string | null
  department_id?: string | null
}
