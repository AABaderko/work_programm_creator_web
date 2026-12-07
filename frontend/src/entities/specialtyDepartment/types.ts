/** Код профессии/специальности из учебных планов и отделение, к которому он отнесён. */
export interface SpecialtyDepartment {
  id: string
  spec_code: string
  /** Название из первой подходящей записи учебного плана (в БД не хранится). */
  spec_name: string | null
  department_id: string | null
}

export interface SpecialtyDepartmentListResponse {
  items: SpecialtyDepartment[]
  total: number
}

export interface UpdateSpecialtyDepartmentRequest {
  /** Явный null снимает назначение отделения. */
  department_id: string | null
}
