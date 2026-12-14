import { z } from 'zod'
import {
  optionalNumber,
  optionalText,
  requiredNumber,
  requiredText,
} from '@/shared/lib/form-fields'
import type { PlanSection } from '@/entities/planSection/types'

export const planSectionFormSchema = z.object({
  number: requiredNumber(1, 100000, 'номер раздела'),
  name: requiredText(300, 'наименование'),
  code: optionalText(20),
  group_code: optionalNumber(1, 100000, 'группа'),
})

export type PlanSectionFormValues = z.infer<typeof planSectionFormSchema>

/** Код раздела «ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА». */
export const PROFESSIONAL_TRAINING_CODE = 5

/** Коды подразделов «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ»: ОГСЭ, ЕН, ОПЦ, ПЦ. */
const PROFESSIONAL_TRAINING_SUBGROUPS: readonly number[] = [6, 7, 9, 10]

/** Относится ли раздел к «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКЕ» или её подразделам. */
export function isProfessionalTrainingSection(
  section: Pick<PlanSection, 'number' | 'group_code'>,
): boolean {
  return (
    section.number === PROFESSIONAL_TRAINING_CODE ||
    section.group_code === PROFESSIONAL_TRAINING_CODE ||
    (section.number !== null &&
      PROFESSIONAL_TRAINING_SUBGROUPS.includes(section.number)) ||
    (section.group_code !== null &&
      PROFESSIONAL_TRAINING_SUBGROUPS.includes(section.group_code))
  )
}
