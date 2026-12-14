/** Группа шаблонов. Новые группы и типы шаблонов добавляются только в backend. */
export type TemplateGroup = 'work_programs' | 'calendar_plans'

/** Файл, приложенный к шаблону. */
export interface TemplateFile {
  id: string
  original_name: string
  size: number
  uploaded_at: string
}

/** Предопределённый шаблон документа из системного справочника. */
export interface DocumentTemplate {
  id: string
  code: string
  group: TemplateGroup
  name: string
  description: string | null
  file: TemplateFile | null
  updated_at: string
}

export interface TemplateListResponse {
  items: DocumentTemplate[]
  total: number
}

/** Подписи групп раздела «Шаблоны». */
export const TEMPLATE_GROUP_LABELS: Record<TemplateGroup, string> = {
  work_programs: 'Рабочие программы',
  calendar_plans: 'Календарно-тематические планы',
}

/** Порядок групп на странице «Шаблоны». */
export const TEMPLATE_GROUP_ORDER: readonly TemplateGroup[] = [
  'work_programs',
  'calendar_plans',
]
