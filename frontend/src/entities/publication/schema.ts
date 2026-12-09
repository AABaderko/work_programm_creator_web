import { z } from 'zod'

export const publicationFormSchema = z
  .object({
    kind: z.enum(['book', 'article', 'electronic', 'normative']),
    language: z.enum(['ru', 'foreign']),
    title: z.string().trim().min(1, 'Укажите заглавие').max(500, 'Максимум 500 символов'),
    authors: z.string().trim().max(300, 'Максимум 300 символов').optional().default(''),
    title_info: z.string().trim().max(300, 'Максимум 300 символов').optional().default(''),
    responsibility: z.string().trim().max(300, 'Максимум 300 символов').optional().default(''),
    edition_info: z.string().trim().max(200, 'Максимум 200 символов').optional().default(''),
    place: z.string().trim().max(200, 'Максимум 200 символов').optional().default(''),
    publisher: z.string().trim().max(200, 'Максимум 200 символов').optional().default(''),
    year: z
      .string()
      .trim()
      .refine((value) => value === '' || /^[0-9]{4}$/.test(value), 'Год — 4 цифры, например 2020')
      .optional()
      .default(''),
    pages: z.string().trim().max(50, 'Максимум 50 символов').optional().default(''),
    physical_info: z.string().trim().max(200, 'Максимум 200 символов').optional().default(''),
    series: z.string().trim().max(300, 'Максимум 300 символов').optional().default(''),
    series_issn: z.string().trim().max(20, 'Максимум 20 символов').optional().default(''),
    notes: z.string().trim().max(500, 'Максимум 500 символов').optional().default(''),
    isbn: z.string().trim().max(30, 'Максимум 30 символов').optional().default(''),
    container_title: z.string().trim().max(500, 'Максимум 500 символов').optional().default(''),
    issue: z.string().trim().max(50, 'Максимум 50 символов').optional().default(''),
    url: z
      .string()
      .trim()
      .max(500, 'Максимум 500 символов')
      .refine(
        (value) => value === '' || /^https?:\/\//i.test(value),
        'URL должен начинаться с http:// или https://',
      )
      .optional()
      .default(''),
  })
  .superRefine((values, ctx) => {
    if (values.kind !== 'electronic') return
    if (!values.url) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['url'],
        message: 'Для электронного ресурса укажите URL',
      })
    }
  })

export type PublicationFormValues = z.infer<typeof publicationFormSchema>
