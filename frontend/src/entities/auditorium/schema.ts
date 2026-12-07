import { z } from 'zod'
import { requiredText } from '@/shared/lib/form-fields'
export const auditoriumGroupFormSchema = z.object({
  name: requiredText(300, 'наименование группы'),
})
export type AuditoriumGroupFormValues = z.infer<typeof auditoriumGroupFormSchema>
export const auditoriumFormSchema = z.object({
  group_id: z.string().uuid('Выберите группу'),
  name: requiredText(300, 'наименование аудитории'),
})
export type AuditoriumFormValues = z.infer<typeof auditoriumFormSchema>
