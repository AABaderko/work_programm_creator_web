import { z } from 'zod'
import { optionalText, requiredNumber, requiredText } from '@/shared/lib/form-fields'

export const competencyFormSchema = z.object({
  code: requiredNumber(1, 2_147_483_647, 'уникальный номер компетенции'),
  index: optionalText(50),
  name: requiredText(1000, 'наименование компетенции'),
})

export type CompetencyFormValues = z.infer<typeof competencyFormSchema>
