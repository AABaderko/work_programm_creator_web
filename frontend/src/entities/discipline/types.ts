/** Дисциплины, семестры, промежуточная аттестация и связи с компетенциями. */

export interface DisciplineHours {
  total_hours: number | null
  self_study_hours: number | null
  consultation_hours: number | null
  mandatory_hours: number | null
  theory_hours: number | null
  practice_hours: number | null
  lab_hours: number | null
  seminar_hours: number | null
  individual_hours: number | null
  group_hours: number | null
  course_project_hours: number | null
  attestation_hours: number | null
  project_hours: number | null
  /** Часы вариативной части (max_Var): только для «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ». */
  variative_hours: number | null
}

export interface SemesterHours {
  self_study_hours: number | null
  consultation_hours: number | null
  total_hours: number | null
  lecture_hours: number | null
  practice_hours: number | null
  lab_hours: number | null
  seminar_hours: number | null
  individual_hours: number | null
  group_hours: number | null
  course_project_hours: number | null
  attestation_hours: number | null
  project_hours: number | null
}

export interface Discipline extends DisciplineHours {
  id: string
  plan_id: string
  section_id: string | null
  index: string | null
  name: string
  /** Вариативная дисциплина: вариативная часть равна всем часам (o_maxN). */
  is_variative: boolean
}

export interface DisciplineSemester extends SemesterHours {
  id: string
  discipline_id: string
  number: number
}

export type ControlType = 1 | 2 | 3 | 4 | 5 | 100

export interface DisciplineControl {
  id: string
  discipline_id: string
  semester_id: string
  control_type: number
  type_name: string
}

export interface DisciplineCompetency {
  id: string
  discipline_id: string
  competency_id: string
}

export interface DisciplineListResponse<T> {
  items: T[]
  total: number
}

export interface CreateDisciplineRequest extends DisciplineHours {
  plan_id: string
  section_id?: string | null
  index?: string | null
  name: string
}

export interface UpdateDisciplineRequest extends Partial<DisciplineHours> {
  section_id?: string | null
  index?: string | null
  name?: string
}

export interface CreateDisciplineSemesterRequest extends SemesterHours {
  discipline_id: string
  number: number
}

export interface UpdateDisciplineSemesterRequest extends Partial<SemesterHours> {
  number?: number
}

export interface CreateDisciplineControlRequest {
  discipline_id: string
  semester_id: string
  control_type: ControlType
}

export interface UpdateDisciplineControlRequest {
  semester_id?: string
  control_type?: ControlType
}

export interface CreateDisciplineCompetencyRequest {
  discipline_id: string
  competency_id: string
}

export interface UpdateDisciplineCompetencyRequest {
  competency_id?: string
}
