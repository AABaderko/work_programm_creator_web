import { z } from 'zod'

/** Общие валидаторы для форм справочников учебного плана (значения полей — строки). */

export function requiredText(max: number, label: string): z.ZodString {
  return z.string().trim().min(1, `Укажите ${label}`).max(max, `Максимум ${max} символов`)
}

export function optionalText(max: number): z.ZodString {
  return z.string().trim().max(max, `Максимум ${max} символов`)
}

export function requiredNumber(min: number, max: number, label: string) {
  return z
    .string()
    .trim()
    .regex(/^\d+$/, `Укажите ${label} числом`)
    .refine((value) => {
      const number = Number(value)
      return number >= min && number <= max
    }, `${label}: от ${min} до ${max}`)
}

export function optionalNumber(min: number, max: number, label: string) {
  return z
    .string()
    .trim()
    .refine((value) => {
      if (value === '') return true
      if (!/^\d+$/.test(value)) return false
      const number = Number(value)
      return number >= min && number <= max
    }, `${label}: от ${min} до ${max}`)
}

export const optionalUuid = z.union([z.string().uuid('Выберите значение из списка'), z.literal('')])

export const optionalDate = z
  .string()
  .refine((value) => value === '' || /^\d{4}-\d{2}-\d{2}$/.test(value), 'Формат: ГГГГ-ММ-ДД')

export const optionalDateTime = z
  .string()
  .refine(
    (value) => value === '' || /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value),
    'Формат: ГГГГ-ММ-ДДTЧЧ:ММ',
  )

/** Число из строкового поля формы; пустое поле превращается в null. */
export function numberOrNull(value: string): number | null {
  return value.trim() === '' ? null : Number(value)
}
