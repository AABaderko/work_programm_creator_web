import { z } from 'zod'
import {
  optionalDate,
  optionalDateTime,
  optionalText,
  requiredNumber,
  requiredText,
} from '@/shared/lib/form-fields'

/** Форма метаданных учебного плана (fgos_version фиксировано: поддерживается только 4). */
export const educationalPlanFormSchema = z.object({
  file_name: requiredText(255, 'имя файла'),
  group_name: optionalText(100),
  spec_code: requiredText(50, 'шифр специальности'),
  spec_name: requiredText(500, 'наименование специальности'),
  document_type: z.enum(['спо', 'нпо']),
  program_kind: z.enum(['профессия', 'специальность']),
  ed_form: z.enum(['очная', 'заочная']),
  year_begin: requiredNumber(1900, 2100, 'год начала подготовки'),
  fgos_number: optionalText(50),
  fgos_date: optionalDate,
  ratif_number: optionalText(50),
  ratif_date: optionalDate,
  ratif_name: optionalText(255),
  changed_at: optionalDateTime,
})

export type EducationalPlanFormValues = z.infer<typeof educationalPlanFormSchema>

/** Очередь загрузки: каждый файл со своим полем группы. */
export const planUploadQueueSchema = z.object({
  items: z.array(
    z.object({
      file: z.custom<File>(
        (value) => typeof File !== 'undefined' && value instanceof File,
        'Выберите файл .osf или .onf',
      ),
      group: optionalText(100),
    }),
  ),
})

export type PlanUploadQueueFormValues = z.infer<typeof planUploadQueueSchema>
