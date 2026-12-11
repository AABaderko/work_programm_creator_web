import { toast } from 'sonner'
import { CheckCheck, MessageSquareReply } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useMarkFeedbackReadMutation, useMyFeedbackQuery } from '@/entities/feedback/hooks'
import {
  FEEDBACK_STATUS_LABELS,
  FEEDBACK_TYPE_LABELS,
  type Feedback,
} from '@/entities/feedback/types'
import { formatDateTime } from '@/shared/lib/date'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Spinner } from '@/shared/ui/spinner'

function safeHref(url: string): string | undefined {
  return url.startsWith('/') && !url.startsWith('//') ? url : undefined
}

function FeedbackItem({ feedback }: { feedback: Feedback }): JSX.Element {
  const markRead = useMarkFeedbackReadMutation()
  const unread = feedback.status === 'answered' && !feedback.user_read_at

  const handleRead = async (): Promise<void> => {
    try {
      await markRead.mutateAsync(feedback.id)
      toast.success('Ответ отмечен прочитанным')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось отметить ответ прочитанным'))
    }
  }

  return (
    <div className="space-y-2 rounded-md border p-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Badge variant="outline">{FEEDBACK_TYPE_LABELS[feedback.type]}</Badge>
        <Badge
          variant={unread ? 'default' : feedback.status === 'answered' ? 'success' : 'secondary'}
        >
          {unread ? 'Новый ответ' : FEEDBACK_STATUS_LABELS[feedback.status]}
        </Badge>
        <span className="text-xs text-muted-foreground">{formatDateTime(feedback.created_at)}</span>
      </div>
      {feedback.page_url ? (
        <p className="text-xs text-muted-foreground">
          Страница:{' '}
          {safeHref(feedback.page_url) ? (
            <a className="underline" href={safeHref(feedback.page_url)}>
              {feedback.page_url}
            </a>
          ) : (
            feedback.page_url
          )}
        </p>
      ) : null}
      <p className="whitespace-pre-line text-sm">{feedback.message}</p>
      {feedback.error_details ? (
        <pre className="max-h-32 overflow-auto rounded bg-muted p-2 text-xs text-muted-foreground">
          {feedback.error_details}
        </pre>
      ) : null}
      {feedback.status === 'answered' ? (
        <div className="space-y-2 rounded-md border border-primary/30 bg-primary/5 p-3">
          <p className="flex items-center gap-2 text-sm font-medium">
            <MessageSquareReply className="h-4 w-4" />
            Ответ администратора
            <span className="text-xs font-normal text-muted-foreground">
              {formatDateTime(feedback.replied_at)}
            </span>
          </p>
          <p className="whitespace-pre-line text-sm">{feedback.admin_reply}</p>
          {unread ? (
            <Button type="button" size="sm" variant="outline" onClick={handleRead}>
              <CheckCheck className="h-4 w-4" />
              Отметить прочитанным
            </Button>
          ) : null}
        </div>
      ) : (
        <p className="text-xs text-muted-foreground">Ожидает ответа администратора.</p>
      )}
    </div>
  )
}

/** Список собственных обращений с ответами администратора. */
export function MyFeedbackList(): JSX.Element {
  const feedbackQuery = useMyFeedbackQuery()

  if (feedbackQuery.isPending) return <Spinner label="Загружаем обращения..." />
  if (feedbackQuery.isError) {
    return (
      <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
        Не удалось загрузить обращения
      </div>
    )
  }

  const items = feedbackQuery.data?.items ?? []
  if (items.length === 0) {
    return (
      <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
        Вы ещё не отправляли обращений
      </div>
    )
  }

  return (
    <div className="max-h-[60vh] space-y-3 overflow-y-auto pr-1">
      {items.map((feedback) => (
        <FeedbackItem key={feedback.id} feedback={feedback} />
      ))}
    </div>
  )
}
