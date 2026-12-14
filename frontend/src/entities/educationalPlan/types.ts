/** Учебный план: метаданные, загруженные из файла .osf/.onf или созданные вручную. */

export type DocumentType = 'спо' | 'нпо'
export type ProgramKind = 'профессия' | 'специальность'
export type EducationForm = 'очная' | 'заочная'

export interface EducationalPlan {
  id: string
  file_name: string
  /** Есть сохранённый файл, который можно скачать. */
  file_id: string | null
  group_name: string | null
  spec_code: string
  spec_name: string
  fgos_version: string
  document_type: string
  /** Профессия или специальность — сохраняется в учебном плане. */
  program_kind: ProgramKind
  ed_form: string
  year_begin: number
  /** Переключатель «Обязательные дифференцированные зачеты» (по умолчанию включен). */
  mandatory_diff_credits: boolean
  fgos_number: string | null
  fgos_date: string | null
  ratif_number: string | null
  ratif_date: string | null
  /** Кто одобрил план (Ratif/@WhoRatif); приписка «План одобрен на заседании» рисуется на UI. */
  ratif_name: string | null
  uploaded_at: string
  changed_at: string | null
}

export interface EducationalPlanListResponse {
  items: EducationalPlan[]
  total: number
}

export interface EducationalPlanQuery {
  search?: string
  group_name?: string
  year_begin?: number
  skip?: number
  limit?: number
}

export interface CreateEducationalPlanRequest {
  file_name: string
  group_name?: string | null
  spec_code: string
  spec_name: string
  fgos_version: '4'
  document_type: DocumentType
  program_kind: ProgramKind
  ed_form: EducationForm
  year_begin: number
  mandatory_diff_credits?: boolean
  fgos_number?: string | null
  fgos_date?: string | null
  ratif_number?: string | null
  ratif_date?: string | null
  ratif_name?: string | null
  changed_at?: string | null
}

export interface UpdateEducationalPlanRequest {
  file_name?: string
  group_name?: string | null
  spec_code?: string
  spec_name?: string
  document_type?: DocumentType
  program_kind?: ProgramKind
  ed_form?: EducationForm
  year_begin?: number
  mandatory_diff_credits?: boolean
  fgos_number?: string | null
  fgos_date?: string | null
  ratif_number?: string | null
  ratif_date?: string | null
  ratif_name?: string | null
  changed_at?: string | null
}

export interface ImportEducationalPlanRequest {
  file: File
  group?: string
  /** Подтверждение обновления существующего плана из файла. */
  confirm_update?: boolean
}
