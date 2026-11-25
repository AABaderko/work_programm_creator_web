import type { EducationalPlanQuery } from '@/entities/educationalPlan/types'
import type { UserQuery } from '@/entities/user/types'

export const queryKeys = {
  session: ['session'] as const,
  users: ['users'] as const,
  roles: ['roles'] as const,
  positions: ['positions'] as const,
  cmks: ['cmks'] as const,
  departments: ['departments'] as const,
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
}
