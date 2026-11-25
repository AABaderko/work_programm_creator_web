/** Учебный план: метаданные, загруженные из файла .osf/.onf или созданные вручную. */

export type DocumentType = 'спо' | 'нпо'
export type EducationForm = 'очная' | 'заочная'

export interface EducationalPlan {
  id: string
  file_name: string
  group_name: string | null
  spec_code: string
  spec_name: string
  fgos_version: string
  document_type: string
  ed_form: string
  year_begin: number
  fgos_number: string | null
  fgos_date: string | null
  ratif_number: string | null
  ratif_date: string | null
  uploaded_at: string
  changed_at: string | null
  /** false — архивная версия, заменённая новой загрузкой того же плана. */
  is_active: boolean
}

export interface EducationalPlanListResponse {
  items: EducationalPlan[]
  total: number
}

export interface EducationalPlanQuery {
  search?: string
  group_name?: string
  skip?: number
  limit?: number
  include_archived?: boolean
}

export interface CreateEducationalPlanRequest {
  file_name: string
  group_name?: string | null
  spec_code: string
  spec_name: string
  fgos_version: '4'
  document_type: DocumentType
  ed_form: EducationForm
  year_begin: number
  fgos_number?: string | null
  fgos_date?: string | null
  ratif_number?: string | null
  ratif_date?: string | null
  changed_at?: string | null
}

export interface UpdateEducationalPlanRequest {
  file_name?: string
  group_name?: string | null
  spec_code?: string
  spec_name?: string
  document_type?: DocumentType
  ed_form?: EducationForm
  year_begin?: number
  fgos_number?: string | null
  fgos_date?: string | null
  ratif_number?: string | null
  ratif_date?: string | null
  changed_at?: string | null
}

export interface ImportEducationalPlanRequest {
  file: File
  group?: string
  /** ISO 8601: резервное время изменения файла, если в XML нет LastWrite/PrevWrite. */
  file_changed_at?: string
  /** Подтверждение архивации текущей версии и создания новой из файла. */
  confirm_update?: boolean
}
