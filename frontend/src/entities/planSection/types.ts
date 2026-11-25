/** Раздел конкретного учебного плана. */
export interface PlanSection {
  id: string
  plan_id: string
  number: number
  name: string
  code: string
  group_code: number | null
}

export interface PlanSectionListResponse {
  items: PlanSection[]
  total: number
}

export interface CreatePlanSectionRequest {
  plan_id: string
  number: number
  name: string
  code: string
  group_code?: number | null
}

export interface UpdatePlanSectionRequest {
  number?: number
  name?: string
  code?: string
  group_code?: number | null
}
