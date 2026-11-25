import { z } from 'zod'
import {
  optionalNumber,
  optionalText,
  requiredNumber,
  requiredText,
} from '@/shared/lib/form-fields'

export const planSectionFormSchema = z.object({
  number: requiredNumber(1, 100000, 'номер раздела'),
  name: requiredText(300, 'наименование'),
  code: optionalText(20),
  group_code: optionalNumber(1, 100000, 'группа'),
})

export type PlanSectionFormValues = z.infer<typeof planSectionFormSchema>
