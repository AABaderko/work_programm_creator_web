/** Код специальности из учебных планов и отделение, к которому он отнесён. */
export interface SpecialtyDepartment {
  id: string
  spec_code: string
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
