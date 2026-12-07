/** Группа (категория) аудиторий учебного плана. */
export interface AuditoriumGroup {
  id: string
  plan_id: string
  name: string
  position: number
}
export interface AuditoriumGroupListResponse {
  items: AuditoriumGroup[]
  total: number
}
export interface CreateAuditoriumGroupRequest {
  plan_id: string
  name: string
}
export interface UpdateAuditoriumGroupRequest {
  name?: string
}
/** Аудитория учебного плана, отнесённая к группе. */
export interface Auditorium {
  id: string
  plan_id: string
  group_id: string | null
  num_order: number
  name: string
  position: number
}
export interface AuditoriumListResponse {
  items: Auditorium[]
  total: number
}
export interface CreateAuditoriumRequest {
  plan_id: string
  group_id: string
  name: string
}
export interface UpdateAuditoriumRequest {
  group_id?: string
  name?: string
}
