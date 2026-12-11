import { useEffect, useState } from 'react'
import { MessageSquare } from 'lucide-react'
import { useFeedbackUnreadQuery } from '@/entities/feedback/hooks'
import { OPEN_FEEDBACK_EVENT } from '@/shared/lib/page-error'
import { Button } from '@/shared/ui/button'
import { cn } from '@/shared/lib/utils'
import { FeedbackDialog } from './feedback-dialog'

interface FeedbackNavButtonProps {
  collapsed?: boolean
}

/** Кнопка обратной связи в самом низу панели навигации. */
export function FeedbackNavButton({ collapsed = false }: FeedbackNavButtonProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const unreadQuery = useFeedbackUnreadQuery()
  const unreadCount = unreadQuery.data?.count ?? 0

  useEffect(() => {
    const handleOpen = (): void => setOpen(true)
    window.addEventListener(OPEN_FEEDBACK_EVENT, handleOpen)
    return () => window.removeEventListener(OPEN_FEEDBACK_EVENT, handleOpen)
  }, [])

  return (
    <>
      <Button
        type="button"
        variant="ghost"
        title="Обратная связь"
        aria-label={
          unreadCount > 0 ? `Обратная связь, новых ответов: ${unreadCount}` : 'Обратная связь'
        }
        className={cn(
          'w-full text-sm font-medium',
          collapsed ? 'justify-center px-0' : 'justify-start gap-3',
        )}
        onClick={() => setOpen(true)}
      >
        <span className="relative shrink-0">
          <MessageSquare className="h-4 w-4" />
          {unreadCount > 0 ? (
            <span className="absolute -right-2 -top-2 flex h-4 min-w-4 items-center justify-center rounded-full bg-destructive px-1 text-[10px] font-semibold leading-none text-destructive-foreground">
              {unreadCount > 99 ? '99+' : unreadCount}
            </span>
          ) : null}
        </span>
        {collapsed ? null : <span>Обратная связь</span>}
      </Button>
      <FeedbackDialog open={open} onOpenChange={setOpen} />
    </>
  )
}
