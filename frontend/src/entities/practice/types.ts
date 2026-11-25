/** Практики, их семестры и связи с компетенциями. */
export interface Practice {
  id: string
  plan_id: string
  section_id: string | null
  index: string | null
  name: string
  total_hours: number | null
}

export interface PracticeSemester {
  id: string
  practice_id: string
  number: number
  hours: number | null
  weeks: number | null
  cwe: number | null
}

export interface PracticeCompetency {
  id: string
  practice_id: string
  competency_id: string
}

export interface PracticeListResponse<T> {
  items: T[]
  total: number
}

export interface CreatePracticeRequest {
  plan_id: string
  section_id?: string | null
  index?: string | null
  name: string
  total_hours?: number | null
}

export interface UpdatePracticeRequest {
  section_id?: string | null
  index?: string | null
  name?: string
  total_hours?: number | null
}

export interface CreatePracticeSemesterRequest {
  practice_id: string
  number: number
  hours?: number | null
  weeks?: number | null
  cwe?: number | null
}

export interface UpdatePracticeSemesterRequest {
  number?: number
  hours?: number | null
  weeks?: number | null
  cwe?: number | null
}

export interface CreatePracticeCompetencyRequest {
  practice_id: string
  competency_id: string
}

export interface UpdatePracticeCompetencyRequest {
  competency_id?: string
}
