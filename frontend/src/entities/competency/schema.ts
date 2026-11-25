import { z } from 'zod'
import { optionalText, requiredText } from '@/shared/lib/form-fields'

export const competencyFormSchema = z.object({
  code: requiredText(50, 'уникальный номер компетенции'),
  index: optionalText(50),
  name: requiredText(1000, 'наименование компетенции'),
})

export type CompetencyFormValues = z.infer<typeof competencyFormSchema>
