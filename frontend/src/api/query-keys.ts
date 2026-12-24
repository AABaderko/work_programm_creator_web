import type { EducationalPlanQuery } from '@/entities/educationalPlan/types'
import type { FeedbackQuery } from '@/entities/feedback/types'
import type { UserQuery } from '@/entities/user/types'
import type { WorkProgramQuery } from '@/entities/workProgram/types'

export const queryKeys = {
  session: ['session'] as const,
  users: ['users'] as const,
  roles: ['roles'] as const,
  positions: ['positions'] as const,
  cmks: ['cmks'] as const,
  departments: ['departments'] as const,
  collegeProfile: ['college-profile'] as const,
  appearance: ['appearance'] as const,
  appearanceLogo: ['appearance', 'logo'] as const,
  appearanceFavicon: ['appearance', 'favicon'] as const,
  userAppearance: ['appearance', 'me'] as const,
  specialtyDepartments: ['specialty-departments'] as const,
  userList: (params: UserQuery) => [...queryKeys.users, 'list', params] as const,
  educationalPlans: ['educational-plans'] as const,
  educationalPlanList: (params: EducationalPlanQuery) =>
    [...queryKeys.educationalPlans, 'list', params] as const,
  educationalPlan: (planId: string) => [...queryKeys.educationalPlans, 'detail', planId] as const,
  baseSections: ['base-sections'] as const,
  planSections: ['plan-sections'] as const,
  planSectionList: (planId: string) => [...queryKeys.planSections, 'list', planId] as const,
  competencies: ['competencies'] as const,
  competencyList: (planId: string) => [...queryKeys.competencies, 'list', planId] as const,
  auditoriumGroups: ['auditorium-groups'] as const,
  auditoriumGroupList: (planId: string) => [...queryKeys.auditoriumGroups, 'list', planId] as const,
  auditoriums: ['auditoriums'] as const,
  auditoriumList: (planId: string) => [...queryKeys.auditoriums, 'list', planId] as const,
  disciplines: ['disciplines'] as const,
  disciplineList: (planId: string) => [...queryKeys.disciplines, 'list', planId] as const,
  disciplineSemesters: ['discipline-semesters'] as const,
  disciplineSemesterList: (disciplineId: string) =>
    [...queryKeys.disciplineSemesters, 'list', disciplineId] as const,
  disciplineControls: ['discipline-controls'] as const,
  disciplineControlList: (disciplineId: string) =>
    [...queryKeys.disciplineControls, 'list', disciplineId] as const,
  disciplineCompetencies: ['discipline-competencies'] as const,
  disciplineCompetencyList: (disciplineId: string) =>
    [...queryKeys.disciplineCompetencies, 'list', disciplineId] as const,
  practices: ['practices'] as const,
  practiceList: (planId: string) => [...queryKeys.practices, 'list', planId] as const,
  practiceSemesters: ['practice-semesters'] as const,
  practiceSemesterList: (practiceId: string) =>
    [...queryKeys.practiceSemesters, 'list', practiceId] as const,
  practiceCompetencies: ['practice-competencies'] as const,
  practiceCompetencyList: (practiceId: string) =>
    [...queryKeys.practiceCompetencies, 'list', practiceId] as const,
  workPrograms: ['work-programs'] as const,
  templates: ['templates'] as const,

  calendarPlans: {
    root: ['calendar-plans'] as const,
    list: (params?: Record<string, unknown>) => ['calendar-plans', 'list', params ?? {}] as const,
    detail: (id: string) => ['calendar-plans', 'detail', id] as const,
    settings: ['calendar-plans', 'settings'] as const,
  },
  publications: ['publications'] as const,
  feedback: ['feedback'] as const,
  feedbackMine: ['feedback', 'mine'] as const,
  feedbackUnread: ['feedback', 'unread'] as const,
  feedbackList: (params: FeedbackQuery) => [...queryKeys.feedback, 'list', params] as const,
  workProgramList: (params: WorkProgramQuery) =>
    [...queryKeys.workPrograms, 'list', params] as const,
  workProgram: (workProgramId: string) =>
    [...queryKeys.workPrograms, 'detail', workProgramId] as const,
  workProgramSamples: (workProgramId: string) =>
    [...queryKeys.workPrograms, 'samples', workProgramId] as const,
  allSamples: (search: string) =>
    [...queryKeys.workPrograms, 'samples', 'all', search || ''] as const,
  sampleContent: (contentId: string) =>
    [...queryKeys.workPrograms, 'samples', 'content', contentId] as const,
  aiSettings: ['settings', 'ai'] as const,
  aiModels: ['settings', 'ai', 'models'] as const,
  availableDisciplines: (planId: string) =>
    [...queryKeys.workPrograms, 'available-disciplines', planId] as const,
  practicalSettings: ['work-programs', 'practical-settings'] as const,
}
