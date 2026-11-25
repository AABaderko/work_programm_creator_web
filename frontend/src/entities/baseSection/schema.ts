import { z } from 'zod'
import { optionalNumber, requiredNumber, requiredText } from '@/shared/lib/form-fields'

export const baseSectionFormSchema = z.object({
  id: requiredNumber(1, 100000, 'код из файла'),
  name: requiredText(200, 'наименование'),
  code: requiredText(20, 'код'),
  parent_id: optionalNumber(1, 100000, 'родительский раздел'),
})

export type BaseSectionFormValues = z.infer<typeof baseSectionFormSchema>
