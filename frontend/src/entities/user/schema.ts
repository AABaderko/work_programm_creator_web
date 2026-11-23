import { z } from 'zod'

const loginField = z
  .string()
  .min(3, 'Минимум 3 символа')
  .max(50, 'Максимум 50 символов')
  .regex(/^[a-zA-Z0-9_.-]+$/, 'Только латиница, цифры, точка, дефис и подчёркивание')

const emailField = z.string().email('Введите корректный email')
const passwordField = z.string().min(8, 'Минимум 8 символов').max(128, 'Максимум 128 символов')
const roleField = z.string().uuid('Выберите роль')

export const createUserSchema = z.object({
  login: loginField,
  email: emailField,
  password: passwordField,
  role_id: roleField,
  is_active: z.boolean(),
})

export const updateUserSchema = z.object({
  login: loginField,
  email: emailField,
  role_id: roleField,
  is_active: z.boolean(),
  // Пустое поле означает «не менять пароль».
  password: z.union([z.literal(''), passwordField]),
})

export type CreateUserFormValues = z.infer<typeof createUserSchema>
export type UpdateUserFormValues = z.infer<typeof updateUserSchema>
