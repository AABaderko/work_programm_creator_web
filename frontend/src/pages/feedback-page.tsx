import { useState } from 'react'
import { Inbox, Search } from 'lucide-react'
import { useFeedbackListQuery } from '@/entities/feedback/hooks'
import {
  FEEDBACK_STATUS_LABELS,
  FEEDBACK_TYPE_LABELS,
  type Feedback,
  type FeedbackStatus,
  type FeedbackType,
} from '@/entities/feedback/types'
import { FeedbackReplyForm } from '@/features/feedback/feedback-reply-form'
import { formatDateTime } from '@/shared/lib/date'
import { useDebouncedValue } from '@/shared/lib/useDebouncedValue'
import { Badge } from '@/shared/ui/badge'
import { Card, CardContent } from '@/shared/ui/card'
import { Input } from '@/shared/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Spinner } from '@/shared/ui/spinner'

type StatusFilter = 'all' | FeedbackStatus
type TypeFilter = 'all' | FeedbackType

function safeHref(url: string): string | undefined {
  return url.startsWith('/') && !url.startsWith('//') ? url : undefined
}

function FeedbackCard({ feedback }: { feedback: Feedback }): JSX.Element {
  const href = safeHref(feedback.page_url)
  return (
    <Card>
      <CardContent className="space-y-3 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-medium">{feedback.user.short_name}</span>
          <span className="text-xs text-muted-foreground">({feedback.user.login})</span>
          <Badge variant="outline">{FEEDBACK_TYPE_LABELS[feedback.type]}</Badge>
          <Badge variant={feedback.status === 'answered' ? 'success' : 'secondary'}>
            {FEEDBACK_STATUS_LABELS[feedback.status]}
          </Badge>
          {feedback.status === 'answered' && !feedback.user_read_at ? (
            <Badge variant="destructive">Не прочитано пользователем</Badge>
          ) : null}
          <span className="ml-auto text-xs text-muted-foreground">
            {formatDateTime(feedback.created_at)}
          </span>
        </div>

        {feedback.page_url ? (
          <p className="text-xs text-muted-foreground">
            Страница:{' '}
            {href ? (
              <a className="underline" href={href} target="_blank" rel="noreferrer">
                {feedback.page_url}
              </a>
            ) : (
              feedback.page_url
            )}
            {feedback.page_title ? ` — ${feedback.page_title}` : null}
          </p>
        ) : null}

        <p className="whitespace-pre-line text-sm">{feedback.message}</p>

        {feedback.error_details ? (
          <details className="rounded-md border bg-muted/40 p-2 text-xs">
            <summary className="cursor-pointer font-medium">Текст ошибки со страницы</summary>
            <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap break-words">
              {feedback.error_details}
            </pre>
          </details>
        ) : null}

        {feedback.status === 'answered' ? (
          <p className="text-xs text-muted-foreground">
            Ответил {feedback.replied_by?.short_name ?? 'администратор'}{' '}
            {formatDateTime(feedback.replied_at)}
            {feedback.user_read_at
              ? ` · прочитано ${formatDateTime(feedback.user_read_at)}`
              : ' · пользователь ещё не прочитал'}
          </p>
        ) : null}

        <FeedbackReplyForm feedback={feedback} />
      </CardContent>
    </Card>
  )
}

/** Страница администратора: все обращения и ответы на них. */
export default function FeedbackPage(): JSX.Element {
  const [status, setStatus] = useState<StatusFilter>('all')
  const [type, setType] = useState<TypeFilter>('all')
  const [search, setSearch] = useState('')
  const debouncedSearch = useDebouncedValue(search, 400)

  const feedbackQuery = useFeedbackListQuery({
    status: status === 'all' ? undefined : status,
    type: type === 'all' ? undefined : type,
    search: debouncedSearch.trim() || undefined,
    limit: 200,
  })

  const items = feedbackQuery.data?.items ?? []
  const total = feedbackQuery.data?.total ?? 0
  const waiting = items.filter((item) => item.status === 'new').length

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Обращения пользователей</h1>
        <p className="mt-1 text-muted-foreground">
          Вопросы, ошибки и предложения. Ответ увидит автор обращения — он получит уведомление и
          сможет прочитать ответ в форме обратной связи.
        </p>
      </div>

      <Card>
        <CardContent className="space-y-4 p-4">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Поиск по тексту, странице или автору"
                aria-label="Поиск обращений"
                className="w-80 pl-9"
              />
            </div>
            <Select value={status} onValueChange={(value) => setStatus(value as StatusFilter)}>
              <SelectTrigger className="w-48" aria-label="Статус обращения">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Все статусы</SelectItem>
                <SelectItem value="new">Ожидают ответа</SelectItem>
                <SelectItem value="answered">Есть ответ</SelectItem>
              </SelectContent>
            </Select>
            <Select value={type} onValueChange={(value) => setType(value as TypeFilter)}>
              <SelectTrigger className="w-48" aria-label="Тип обращения">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Все типы</SelectItem>
                <SelectItem value="question">Вопрос</SelectItem>
                <SelectItem value="error">Ошибка</SelectItem>
                <SelectItem value="suggestion">Предложение</SelectItem>
              </SelectContent>
            </Select>
            <span className="ml-auto flex items-center gap-2 text-sm text-muted-foreground">
              <Inbox className="h-4 w-4" />
              Всего: {total} · ждут ответа: {waiting}
            </span>
          </div>

          {feedbackQuery.isPending ? <Spinner label="Загружаем обращения..." /> : null}
          {feedbackQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить обращения
            </div>
          ) : null}
          {feedbackQuery.data && items.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Обращений не найдено
            </div>
          ) : null}
          <div className="space-y-3">
            {items.map((feedback) => (
              <FeedbackCard key={feedback.id} feedback={feedback} />
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
