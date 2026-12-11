import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useReplyFeedbackMutation } from '@/entities/feedback/hooks'
import { feedbackReplySchema, type FeedbackReplyValues } from '@/entities/feedback/schema'
import type { Feedback } from '@/entities/feedback/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Label } from '@/shared/ui/label'
import { Textarea } from '@/shared/ui/textarea'

/** Форма ответа администратора на обращение. */
export function FeedbackReplyForm({ feedback }: { feedback: Feedback }): JSX.Element {
  const mutation = useReplyFeedbackMutation()
  const form = useForm<FeedbackReplyValues>({
    resolver: zodResolver(feedbackReplySchema),
    defaultValues: { reply: feedback.admin_reply },
  })

  const handleSubmit = async (values: FeedbackReplyValues): Promise<void> => {
    try {
      await mutation.mutateAsync({ feedbackId: feedback.id, reply: values.reply })
      toast.success(feedback.status === 'answered' ? 'Ответ обновлён' : 'Ответ отправлен')
      form.reset({ reply: values.reply })
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось отправить ответ'))
    }
  }

  return (
    <form className="space-y-2" onSubmit={form.handleSubmit(handleSubmit)} noValidate>
      <Label htmlFor={`feedback-reply-${feedback.id}`}>Ответ администратора</Label>
      <Textarea
        id={`feedback-reply-${feedback.id}`}
        rows={3}
        placeholder="Ответ увидит автор обращения"
        {...form.register('reply')}
      />
      <FormError message={form.formState.errors.reply?.message} />
      <Button type="submit" size="sm" disabled={mutation.isPending}>
        {mutation.isPending
          ? 'Отправляем...'
          : feedback.status === 'answered'
            ? 'Обновить ответ'
            : 'Ответить'}
      </Button>
    </form>
  )
}
