import { z } from 'zod'

/** Схема нового обращения: тип и текст меняются, страница и ошибка подставляются. */
export const feedbackFormSchema = z.object({
  type: z.enum(['question', 'error', 'suggestion']),
  page_url: z
    .string()
    .trim()
    .max(1000, 'Максимум 1000 символов')
    .refine(
      (value) => value === '' || (value.startsWith('/') && !value.startsWith('//')),
      'Адрес страницы должен начинаться с /',
    )
    .optional()
    .default(''),
  page_title: z.string().trim().max(300, 'Максимум 300 символов').optional().default(''),
  message: z
    .string()
    .trim()
    .min(10, 'Опишите обращение подробнее (минимум 10 символов)')
    .max(5000, 'Максимум 5000 символов'),
  error_details: z.string().trim().max(10000, 'Максимум 10000 символов').optional().default(''),
})

export type FeedbackFormValues = z.infer<typeof feedbackFormSchema>

/** Схема ответа администратора на обращение. */
export const feedbackReplySchema = z.object({
  reply: z.string().trim().min(1, 'Введите текст ответа').max(5000, 'Максимум 5000 символов'),
})

export type FeedbackReplyValues = z.infer<typeof feedbackReplySchema>
