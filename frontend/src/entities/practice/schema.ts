import { z } from 'zod'
import {
  optionalNumber,
  optionalText,
  optionalUuid,
  requiredNumber,
  requiredText,
} from '@/shared/lib/form-fields'

const hours = (label: string) => optionalNumber(0, 100000, label)

export const practiceFormSchema = z.object({
  section_id: optionalUuid,
  index: optionalText(50),
  name: requiredText(500, 'наименование практики'),
  total_hours: hours('Всего часов'),
})

export type PracticeFormValues = z.infer<typeof practiceFormSchema>

export const practiceSemesterFormSchema = z.object({
  number: requiredNumber(1, 100, 'номер семестра'),
  hours: hours('Всего часов'),
  weeks: hours('Недель'),
  cwe: hours('Дней'),
})

export type PracticeSemesterFormValues = z.infer<typeof practiceSemesterFormSchema>

export const practiceCompetencyFormSchema = z.object({
  competency_id: z.string().uuid('Выберите компетенцию'),
})

export type PracticeCompetencyFormValues = z.infer<typeof practiceCompetencyFormSchema>
