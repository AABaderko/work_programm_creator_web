/** Компетенция учебного плана. */
export interface Competency {
  id: string
  plan_id: string
  code: string
  index: string
  name: string
}

export interface CompetencyListResponse {
  items: Competency[]
  total: number
}

export interface CreateCompetencyRequest {
  plan_id: string
  code: string
  index: string
  name: string
}

export interface UpdateCompetencyRequest {
  code?: string
  index?: string
  name?: string
}
