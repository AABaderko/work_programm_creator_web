export interface GoalSegment {
  id: string
  type: 'text' | 'fill' | 'choice'
  text?: string
  options?: string[]
}

export interface GoalTemplate {
  paragraphs: GoalSegment[][]
}

export interface GoalData {
  fills: Record<string, string>
  choices: Record<string, string>
}

export interface LessonTypeConfig {
  name: string
  goal_template: GoalTemplate | null
}

export interface LessonKindConfig {
  code: string
  name: string
  hour_sources: string[]
  numbered: boolean
  lesson_types: LessonTypeConfig[]
  enabled: boolean
}

export interface CalendarPlanSettings {
  lesson_kinds: LessonKindConfig[]
  updated_at: string | null
}

export interface CalendarPlanLesson {
  id: string
  position: number
  lesson_number: number
  theme_title: string
  hours: number
  lesson_type: string
  lesson_kind: string
  goal: string | null
  homework: string | null
  source_theme_id: string | null
  source_entry_id: string | null
  semester: number | null
  work_number: number | null
  goal_data: GoalData | null
  is_locked: boolean
  rp_section_title: string | null
  rp_section_number: number | null
  rp_section_id: string | null
  rp_section_hours_text: string | null
  rp_theme_title: string | null
  rp_theme_number: string | null
  rp_theme_hours_text: string | null
  theme_available_kinds: string[]
}

export interface SemesterHoursRow {
  semester: number
  lecture_hours: number
  practice_hours: number
  lab_hours: number
  self_study_hours: number
  consultation_hours: number
  course_project_hours: number
  individual_hours: number
  seminar_hours: number
  total_hours: number
}

export interface CalendarPlan {
  id: string
  work_program_id: string
  course: number
  semesters: number[]
  discipline_code: string | null
  discipline_name: string
  specialty_code: string | null
  specialty_name: string | null
  specialty_title: string | null
  group_name: string | null
  academic_year: string | null
  deputy_director_name: string | null
  teacher_name: string | null
  cmk_chair_name: string | null
  has_docx: boolean
  has_pdf: boolean
  docx_file_name: string | null
  pdf_file_name: string | null
  created_at: string
  updated_at: string
}

export interface CalendarPlanDetail extends CalendarPlan {
  lessons: CalendarPlanLesson[]
  hours_table: HoursTableRow[]
  hours_mismatches: string[]
  theme_hours_status: ThemeHoursStatus[]
  section_hours_status: SectionHoursStatus[]
  linked_teacher_name: string | null
  linked_deputy_director_name: string | null
  linked_cmk_chair_name: string | null
}

export interface CalendarPlanListResponse {
  items: CalendarPlan[]
  total: number
}

export interface CalendarPlanCreatePayload {
  work_program_id: string
  course?: number | null
}

export interface CalendarPlanUpdatePayload {
  deputy_director_name?: string | null
  teacher_name?: string | null
  cmk_chair_name?: string | null
  reset_teacher?: boolean
  reset_deputy?: boolean
  reset_cmk?: boolean
}

export interface LessonWritePayload {
  theme_title: string
  hours: number
  lesson_kind: string
  lesson_type?: string
  goal_data?: GoalData | null
  homework?: string | null
  source_theme_id?: string | null
  source_entry_id?: string | null
}

export interface LessonPartialPayload {
  theme_title?: string
  hours?: number
  lesson_kind?: string
  lesson_type?: string
  goal_data?: GoalData | null
  homework?: string | null
}

export interface LessonCreatePayload {
  after_lesson_id: string | null
  theme_title?: string
  hours?: number
  lesson_kind?: string
  lesson_type?: string
  goal_data?: GoalData | null
  homework?: string | null
  /** Для занятий курсового проектирования — семестр размещения. */
  semester?: number | null
}

export interface LessonSplitPayload {
  hours: number
}

export type LessonMoveDirection = 'up' | 'down'

export interface HoursTableCell {
  semester: number
  plan: number
  used: number
}

export interface HoursTableRow {
  source: string
  label: string
  cells: HoursTableCell[]
  total_plan: number
  total_used: number
  exceeded: boolean
  /** Часы недобраны: в каком-то семестре выставлено меньше плана. */
  underfilled: boolean
  split: boolean
}

export interface ThemeHoursCell {
  source: string
  label: string
  plan: number
  used: number
}

export interface ThemeHoursStatus {
  theme_id: string
  underfilled: boolean
  exceeded: boolean
  cells: ThemeHoursCell[]
}

export interface SectionHoursStatus {
  section_id: string
  underfilled: boolean
  exceeded: boolean
  cells: ThemeHoursCell[]
}
