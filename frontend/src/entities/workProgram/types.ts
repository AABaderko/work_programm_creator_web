export type WorkProgramFileKind = 'docx' | 'pdf'
export type CompetencyKind = 'skill' | 'knowledge'
export type AssessmentSection = 'skills' | 'knowledge'
export type AssessmentColumn = 'result' | 'criteria' | 'method'
export type AttestationType = 'проект' | 'работа'

export type PracticalComponent =
  | 'self_study'
  | 'theory'
  | 'practice'
  | 'lab'
  | 'course_project'
  | 'consultations'
  | 'attestation'

export interface PracticalSettings {
  practical_components: PracticalComponent[]
  updated_at: string | null
}

export type SampleStatus = 'processing' | 'ready' | 'failed'
export interface SampleContent {
  id: string
  position: number
  discipline_code: string | null
  discipline_name: string
  spec_code: string | null
  /** Подходит ли программа для текущей РП (null — вне контекста РП). */
  matches: boolean | null
}
export interface SampleProgram {
  id: string
  discipline_code: string | null
  discipline_name: string
  status: SampleStatus
  ai_error: string | null
  spec_code: string | null
  file_name: string | null
  preview_file_name: string | null
  has_preview_pdf: boolean
  created_by_id: string | null
  created_by_name: string | null
  created_at: string
  contents: SampleContent[]
}

/** Структура программы, извлечённая ИИ (формат рабочих программ). */
export interface SampleThemeEntryData {
  kind: ThemeEntryKind
  title: string | null
  hours: number
}
export interface SampleThemeData {
  title: string
  content: string | null
  total_hours: number
  competency_codes: string[]
  entries: SampleThemeEntryData[]
}
export interface SampleSectionData {
  semester: number
  title: string
  themes: SampleThemeData[]
}
export interface SampleCompetencyGroupData {
  code: string
  skills: string[]
  knowledge: string[]
}
export interface SampleAssessmentRowData {
  section: AssessmentSection
  column: AssessmentColumn
  text: string
}
export interface SampleEditionData {
  kind: 'book' | 'article' | 'electronic' | 'normative'
  title: string
  authors: string | null
  year: number | null
  url: string | null
}
export interface SampleContentData {
  sections: SampleSectionData[]
  competencies: SampleCompetencyGroupData[]
  assessment_rows: SampleAssessmentRowData[]
  editions: SampleEditionData[]
}
/** Содержимое одной программы из файла с метаданными записи. */
export interface SampleContentFull {
  id: string
  position: number
  discipline_code: string | null
  discipline_name: string
  spec_code: string | null
  sample_id: string
  file_name: string | null
  status: SampleStatus
  data: SampleContentData
}
export interface SampleProgramQuery {
  search?: string
  skip?: number
  limit?: number
}

export interface HoursRow {
  key: string
  label: string
  hours: number
  /** Источники часов, перенесенных в счет дифференцированного зачета (лекции/практика/лаб.). */
  moved_from?: string[]
}

export interface WorkProgramHours {
  total_max: number
  practice_total: number
  practical_components: string[]
  attestation_type: AttestationType | null
  /** Тип задан учебным планом — редактировать нельзя. */
  attestation_type_locked: boolean
  /** Переключатель «Обязательные дифференцированные зачеты» из учебного плана. */
  mandatory_diff_credits: boolean
  rows: HoursRow[]
  /** Промежуточная аттестация, разбитая по типам из учебного плана. */
  attestation_rows: HoursRow[]
}

export interface CompetencyRow {
  id: string
  competency_id: string
  kind: CompetencyKind
  text: string
  position: number
}

export interface ThemeEntry {
  id: string
  kind: ThemeEntryKind
  title: string | null
  hours: number
  position: number
  label: string
}

export type ThemeEntryKind = 'content' | 'lecture' | 'practice' | 'lab' | 'self_study'

export interface Theme {
  id: string
  title: string
  content: string | null
  total_hours: number
  competency_codes: string[]
  position: number
  number: string
  effective_hours: number
  entries: ThemeEntry[]
}

export interface Section {
  id: string
  semester: number
  title: string
  position: number
  number: number
  total_hours: number
  practical_hours: number
  self_study_hours: number
  has_practical_lab: boolean
  themes: Theme[]
}

export interface AssessmentRow {
  id: string
  section: AssessmentSection
  column: AssessmentColumn
  text: string
  position: number
}

export interface ResponsiblePerson {
  label: string
  full_name: string | null
  /** Актуальное значение связанного справочника. */
  linked_full_name: string | null
  /** Создателя программы менять нельзя. */
  editable: boolean
}

export interface WorkProgramCompetency {
  id: string
  index: string
  code: number
  name: string
}

export interface SemesterHours {
  number: number
  total_hours: number
  theory_hours: number
  practice_hours: number
  lab_hours: number
  self_study_hours: number
  individual_project_hours: number
}

export interface ValidationItem {
  step: number
  message: string
}

export interface WorkProgram {
  id: string
  plan_id: string
  discipline_id: string
  created_by_id: string | null
  created_by_name: string | null
  year_begin: number
  group_name: string | null
  spec_code: string
  spec_name: string
  discipline_index: string | null
  discipline_name: string
  current_step: number
  is_completed: boolean
  verified: boolean
  created_at: string
  updated_at: string
  has_docx: boolean
  has_pdf: boolean
  docx_file_name: string | null
  pdf_file_name: string | null
  discipline_semester_numbers: number[]
}

export interface WorkProgramDetail extends WorkProgram {
  sample_program: SampleProgram | null
  hours: WorkProgramHours
  competency_rows: CompetencyRow[]
  sections: Section[]
  auditorium_ids: string[]
  editions: WorkProgramEdition[]
  assessment_rows: AssessmentRow[]
  responsible: ResponsiblePerson[]
  competencies: WorkProgramCompetency[]
  discipline_total_hours: number
  discipline_semesters: SemesterHours[]
  validation_errors: ValidationItem[]
  generation_errors: ValidationItem[]
  /** У пользователя есть файлы примерных программ в обработке ИИ. */
  samples_processing: boolean
}

export interface WorkProgramListResponse {
  items: WorkProgram[]
  total: number
}

export interface SampleProgramListResponse {
  items: SampleProgram[]
  total: number
}

export interface WorkProgramQuery {
  skip?: number
  limit?: number
  only_own?: boolean
}

export interface CreateWorkProgramRequest {
  plan_id: string
  discipline_id: string
  group_name?: string
}

/** Категория источника: основной список или дополнительные источники. */
export type EditionCategory = 'main' | 'additional'

/** Данные прикрепления источника при сохранении программы. */
export interface WorkProgramEditionWrite {
  publication_id: string
  access_date: string | null
  category: EditionCategory
}

/** Прикреплённый к программе источник с датой обращения. */
export interface WorkProgramEdition {
  publication_id: string
  access_date: string | null
  category: EditionCategory
  kind: 'book' | 'article' | 'electronic' | 'normative'
  title: string
  reference: string
}

export interface UpdateWorkProgramRequest {
  group_name?: string | null
  verified?: boolean
  sample_program_id?: string | null
  hours?: WorkProgramHours
  competency_rows?: Array<{
    competency_id: string
    kind: CompetencyKind
    text: string
  }>
  sections?: Array<{
    semester: number
    title: string
    themes: Array<{
      title: string
      content?: string | null
      total_hours: number
      competency_codes?: string[]
      entries: Array<{
        kind: ThemeEntryKind
        title?: string | null
        hours: number
      }>
    }>
  }>
  auditorium_ids?: string[]
  editions?: WorkProgramEditionWrite[]
  assessment_rows?: Array<{
    section: AssessmentSection
    column: AssessmentColumn
    text: string
  }>
  responsible?: Array<{
    label: string
    full_name: string | null
  }>
}

export interface AvailableDiscipline {
  id: string
  plan_id: string
  index: string | null
  name: string
  total_hours: number | null
}

export interface ValidationResponse {
  errors: ValidationItem[]
  can_generate: boolean
}
