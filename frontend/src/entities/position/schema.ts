import { z } from 'zod'

/** Код справочника: совпадает с DirectoryCodeStr на бэкенде. */
const codeField = z
  .string()
  .trim()
  .min(2, 'Минимум 2 символа')
  .max(50, 'Максимум 50 символов')
  .regex(/^[a-zA-Zа-яА-ЯёЁ0-9_-]+$/, 'Только буквы, цифры, дефис и подчёркивание')

const nameField = z.string().trim().min(1, 'Укажите наименование').max(150, 'Максимум 150 символов')

export const positionFormSchema = z.object({
  code: codeField,
  name: nameField,
})

export type PositionFormValues = z.infer<typeof positionFormSchema>
