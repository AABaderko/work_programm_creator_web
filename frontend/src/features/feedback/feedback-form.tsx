import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import { AlertTriangle } from 'lucide-react'
import { feedbackFormSchema, type FeedbackFormValues } from '@/entities/feedback/schema'
import { usePageError } from '@/shared/lib/use-page-error'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Textarea } from '@/shared/ui/textarea'
import { currentPageUrl } from './lib/feedback-context'

interface FeedbackFormProps {
  defaultValues: FeedbackFormValues
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: FeedbackFormValues) => Promise<void>
}

/** Автоформа обращения: страница и ошибка подставляются автоматически. */
export function FeedbackForm({
  defaultValues,
  isSubmitting,
  submitLabel,
  onCancel,
  onSubmit,
}: FeedbackFormProps): JSX.Element {
  const form = useForm<FeedbackFormValues>({
    resolver: zodResolver(feedbackFormSchema),
    defaultValues,
  })
  const errors = form.formState.errors
  const errorDetails = form.watch('error_details')
  const pageUrl = form.watch('page_url')
  const pageTitle = form.watch('page_title')
  const pageError = usePageError()
  const detectedError = pageError && pageError.pageUrl === currentPageUrl() ? pageError : null

  const useDetectedError = (): void => {
    if (!detectedError) return
    form.setValue('type', 'error', { shouldDirty: true })
    form.setValue('error_details', detectedError.details, { shouldDirty: true })
  }

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <input type="hidden" {...form.register('page_title')} />

      <div className="space-y-2">
        <Label htmlFor="feedback-type">Тип обращения</Label>
        <Controller
          control={form.control}
          name="type"
          render={({ field }) => (
            <Select value={field.value} onValueChange={field.onChange}>
              <SelectTrigger id="feedback-type" aria-label="Тип обращения">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="question">Вопрос</SelectItem>
                <SelectItem value="error">Ошибка</SelectItem>
                <SelectItem value="suggestion">Предложение</SelectItem>
              </SelectContent>
            </Select>
          )}
        />
        <FormError message={errors.type?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="feedback-page">Страница</Label>
        <Input id="feedback-page" value={pageUrl} readOnly aria-label="Страница" />
        {pageTitle ? <p className="text-xs text-muted-foreground">{pageTitle}</p> : null}
        <FormError message={errors.page_url?.message} />
      </div>

      {detectedError ? (
        <div className="space-y-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm">
          <p className="flex items-center gap-2 font-medium text-amber-900">
            <AlertTriangle className="h-4 w-4" />
            На этой странице зафиксирована ошибка
          </p>
          <p className="break-words font-mono text-xs text-amber-900">{detectedError.message}</p>
          {errorDetails === detectedError.details ? (
            <p className="text-xs text-amber-800">Текст ошибки уже подставлен в форму.</p>
          ) : (
            <Button type="button" size="sm" variant="outline" onClick={useDetectedError}>
              Подставить ошибку
            </Button>
          )}
        </div>
      ) : null}

      <div className="space-y-2">
        <Label htmlFor="feedback-message">Сообщение</Label>
        <Textarea
          id="feedback-message"
          rows={5}
          placeholder="Опишите вопрос или ошибку: что вы делали и что произошло"
          {...form.register('message')}
        />
        <FormError message={errors.message?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="feedback-error-details">Текст ошибки</Label>
        <Textarea
          id="feedback-error-details"
          rows={4}
          className="font-mono text-xs"
          placeholder="Если на странице была ошибка, её текст появится здесь автоматически"
          {...form.register('error_details')}
        />
        <FormError message={errors.error_details?.message} />
      </div>

      <div className="flex justify-end gap-2">
        <Button type="button" variant="outline" onClick={onCancel}>
          Отмена
        </Button>
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Отправляем...' : submitLabel}
        </Button>
      </div>
    </form>
  )
}
