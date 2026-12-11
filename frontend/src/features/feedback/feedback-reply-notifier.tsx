import { useEffect, useRef } from 'react'
import { toast } from 'sonner'
import { useFeedbackUnreadQuery } from '@/entities/feedback/hooks'
import { OPEN_FEEDBACK_EVENT } from '@/shared/lib/page-error'

/** Показывает уведомление, когда у пользователя появляется новый ответ. */
export function FeedbackReplyNotifier(): null {
  const unreadQuery = useFeedbackUnreadQuery()
  const count = unreadQuery.data?.count
  const previous = useRef<number | null>(null)

  useEffect(() => {
    if (count === undefined) return
    const before = previous.current
    previous.current = count
    // Первая загрузка: показываем уведомление, если ответ уже ждёт пользователя.
    if (before === null ? count <= 0 : count <= before) return

    toast.success('Администратор ответил на ваше обращение', {
      description: 'Откройте «Обратную связь», чтобы прочитать ответ.',
      action: {
        label: 'Открыть',
        onClick: () => window.dispatchEvent(new Event(OPEN_FEEDBACK_EVENT)),
      },
    })
  }, [count])

  return null
}
