import { z } from 'zod'

const codeField = z
  .string()
  .trim()
  .min(2, 'Минимум 2 символа')
  .max(50, 'Максимум 50 символов')
  .regex(/^[a-zA-Zа-яА-ЯёЁ0-9_-]+$/, 'Только буквы, цифры, дефис и подчёркивание')

const nameField = z
  .string()
  .trim()
  .min(1, 'Укажите наименование')
  .max(150, 'Максимум 150 символов')

/** Идентификатор председателя; пустая строка означает «не назначен». */
const chairField = z.union([z.string().uuid('Выберите председателя из списка'), z.literal('')])

export const cmkFormSchema = z.object({
  code: codeField,
  name: nameField,
  chair_id: chairField,
})

export type CmkFormValues = z.infer<typeof cmkFormSchema>
