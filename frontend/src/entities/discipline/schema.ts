import { z } from 'zod'
import {
  numberOrNull,
  optionalNumber,
  optionalText,
  optionalUuid,
  requiredNumber,
  requiredText,
} from '@/shared/lib/form-fields'

interface HourFieldLabel {
  name: string
  label: string
  placeholder?: string
}

const hour = (label: string) => optionalNumber(0, 100000, label)

/** Поля часов дисциплины (значения в форме — строки). */
export const DISCIPLINE_HOUR_FIELDS: readonly HourFieldLabel[] = [
  { name: 'total_hours', label: 'Всего часов' },
  { name: 'self_study_hours', label: 'Самостоятельная работа' },
  { name: 'consultation_hours', label: 'Консультации' },
  { name: 'mandatory_hours', label: 'Обязательные часы' },
  { name: 'theory_hours', label: 'Теория' },
  { name: 'practice_hours', label: 'Практические занятия' },
  { name: 'lab_hours', label: 'Лабораторные занятия' },
  { name: 'seminar_hours', label: 'Семинарные занятия' },
  { name: 'individual_hours', label: 'Индивидуальные занятия' },
  { name: 'group_hours', label: 'Мелкогрупповые занятия' },
  { name: 'course_project_hours', label: 'Курсовое проектирование' },
  { name: 'attestation_hours', label: 'Промежуточная аттестация' },
  { name: 'project_hours', label: 'Индивидуальный проект' },
  {
    name: 'variative_hours',
    label: 'Вариативная часть',
    placeholder: 'Только для разделов «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ»',
  },
]

/** Поля часов семестра дисциплины. */
export const DISCIPLINE_SEMESTER_HOUR_FIELDS: readonly HourFieldLabel[] = [
  { name: 'self_study_hours', label: 'Самостоятельная работа' },
  { name: 'consultation_hours', label: 'Консультации' },
  { name: 'total_hours', label: 'Всего часов' },
  { name: 'lecture_hours', label: 'Лекции' },
  { name: 'practice_hours', label: 'Практические занятия' },
  { name: 'lab_hours', label: 'Лабораторные занятия' },
  { name: 'seminar_hours', label: 'Семинарные занятия' },
  { name: 'individual_hours', label: 'Индивидуальные занятия' },
  { name: 'group_hours', label: 'Мелкогрупповые занятия' },
  { name: 'course_project_hours', label: 'Курсовое проектирование' },
  { name: 'attestation_hours', label: 'Промежуточная аттестация' },
  { name: 'project_hours', label: 'Индивидуальный проект' },
]

export const disciplineFormSchema = z.object({
  section_id: optionalUuid,
  index: optionalText(50),
  name: requiredText(500, 'наименование дисциплины'),
  total_hours: hour('Всего часов'),
  self_study_hours: hour('Самостоятельная работа'),
  consultation_hours: hour('Консультации'),
  mandatory_hours: hour('Обязательные часы'),
  theory_hours: hour('Теория'),
  practice_hours: hour('Практические занятия'),
  lab_hours: hour('Лабораторные занятия'),
  seminar_hours: hour('Семинарные занятия'),
  individual_hours: hour('Индивидуальные занятия'),
  group_hours: hour('Мелкогрупповые занятия'),
  course_project_hours: hour('Курсовое проектирование'),
  attestation_hours: hour('Промежуточная аттестация'),
  project_hours: hour('Индивидуальный проект'),
  variative_hours: hour('Вариативная часть'),
})

export type DisciplineFormValues = z.infer<typeof disciplineFormSchema>

/**
 * Схема формы дисциплины с проверкой раздела: вариативная часть задается
 * только дисциплинам раздела «ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА» и его подразделов.
 */
export function disciplineFormSchemaForSections(
  professionalSectionIds: ReadonlySet<string>,
): z.ZodEffects<typeof disciplineFormSchema> {
  return disciplineFormSchema.superRefine((values, ctx) => {
    const variative = numberOrNull(values.variative_hours ?? '')
    if (variative === null || variative <= 0) return
    if (!professionalSectionIds.has(values.section_id)) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['variative_hours'],
        message:
          'Вариативная часть задается только для раздела «ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА» и его подразделов',
      })
    }
  })
}

export const disciplineSemesterFormSchema = z.object({
  number: requiredNumber(1, 100, 'номер семестра'),
  self_study_hours: hour('Самостоятельная работа'),
  consultation_hours: hour('Консультации'),
  total_hours: hour('Всего часов'),
  lecture_hours: hour('Лекции'),
  practice_hours: hour('Практические занятия'),
  lab_hours: hour('Лабораторные занятия'),
  seminar_hours: hour('Семинарные занятия'),
  individual_hours: hour('Индивидуальные занятия'),
  group_hours: hour('Мелкогрупповые занятия'),
  course_project_hours: hour('Курсовое проектирование'),
  attestation_hours: hour('Промежуточная аттестация'),
  project_hours: hour('Индивидуальный проект'),
})

export type DisciplineSemesterFormValues = z.infer<typeof disciplineSemesterFormSchema>

export const CONTROL_TYPE_OPTIONS = [
  { value: '1', label: 'Экзамен' },
  { value: '2', label: 'Зачёт' },
  { value: '3', label: 'Дифференцированный зачёт' },
  { value: '4', label: 'Курсовой проект' },
  { value: '5', label: 'Курсовая работа' },
  { value: '100', label: 'Другое' },
] as const

export const disciplineControlFormSchema = z.object({
  semester_id: z.string().uuid('Выберите семестр'),
  control_type: z
    .string()
    .min(1, 'Выберите тип аттестации')
    .refine(
      (value) => CONTROL_TYPE_OPTIONS.some((option) => option.value === value),
      'Недопустимый тип аттестации',
    ),
})

export type DisciplineControlFormValues = z.infer<typeof disciplineControlFormSchema>

export const disciplineCompetencyFormSchema = z.object({
  competency_id: z.string().uuid('Выберите компетенцию'),
})

export type DisciplineCompetencyFormValues = z.infer<typeof disciplineCompetencyFormSchema>
