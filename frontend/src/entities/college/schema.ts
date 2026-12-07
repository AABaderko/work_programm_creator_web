import { z } from 'zod'
import { optionalText } from '@/shared/lib/form-fields'

/** Форма реквизитов организации: пустые значения допустимы. */
export const collegeProfileFormSchema = z.object({
  ministry_name: optionalText(255),
  organization_name: optionalText(500),
  organization_short_name: optionalText(255),
})

export type CollegeProfileFormValues = z.infer<typeof collegeProfileFormSchema>
