/** Должность пользователя (системные должности не удаляются). */
export interface Position {
  id: string
  code: string
  name: string
  is_system: boolean
}

export interface CreatePositionRequest {
  code: string
  name: string
}

export interface UpdatePositionRequest {
  code?: string
  name?: string
}
