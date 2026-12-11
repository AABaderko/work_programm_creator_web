import { z } from 'zod'

const loginField = z
  .string()
  .min(3, 'Минимум 3 символа')
  .max(50, 'Максимум 50 символов')
  .regex(/^[a-zA-Z0-9_.-]+$/, 'Только латиница, цифры, точка, дефис и подчёркивание')

const emailField = z.string().email('Введите корректный email')
const passwordField = z.string().min(8, 'Минимум 8 символов').max(128, 'Максимум 128 символов')
const roleField = z.string().uuid('Выберите роль')

const fullNameField = z.string().min(1, 'Укажите ФИО').max(200, 'Максимум 200 символов')

/** Идентификатор справочника, допускающий «пустое» значение в форме (пустая строка = не выбрано). */
const optionalIdField = z.union([z.string().uuid('Выберите из списка'), z.literal('')])

export const createUserSchema = z.object({
  login: loginField,
  full_name: fullNameField,
  email: emailField,
  password: passwordField,
  role_id: roleField,
  position_id: optionalIdField,
  cmk_id: optionalIdField,
  is_active: z.boolean(),
})

export const updateUserSchema = z.object({
  login: loginField,
  full_name: fullNameField,
  email: emailField,
  password: z.union([z.literal(''), passwordField]),
  role_id: roleField,
  position_id: optionalIdField,
  cmk_id: optionalIdField,
  is_active: z.boolean(),
})

export type CreateUserFormValues = {
  login: string
  full_name: string
  email: string
  password: string
  role_id: string
  position_id: string
  cmk_id: string
  is_active: boolean
}

export type UpdateUserFormValues = {
  login: string
  full_name: string
  email: string
  password: string
  role_id: string
  position_id: string
  cmk_id: string
  is_active: boolean
}

/** Смена пароля пользователем лично: требуется текущий пароль. */
export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, 'Введите текущий пароль'),
    new_password: passwordField,
    confirm_password: z.string().min(1, 'Повторите новый пароль'),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    path: ['confirm_password'],
    message: 'Пароли не совпадают',
  })

export type ChangePasswordFormValues = {
  current_password: string
  new_password: string
  confirm_password: string
}
