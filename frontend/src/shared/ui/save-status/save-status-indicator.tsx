import { Loader2, Save, TriangleAlert } from 'lucide-react'
import { cn } from '@/shared/lib/utils'
import { useSaveStatus, type SaveStatus } from './save-status-store'

interface SaveStatusView {
  className: string
  icon: JSX.Element
  label: string
}

function statusView(status: SaveStatus): SaveStatusView | null {
  switch (status) {
    case 'saving':
      return {
        className: 'border-primary/40 bg-background text-foreground',
        icon: <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />,
        label: 'Сохранение…',
      }
    case 'saved':
      return {
        className:
          'border-green-200 bg-green-100 text-green-800 dark:border-green-900 dark:bg-green-950 dark:text-green-300',
        icon: <Save className="h-3.5 w-3.5" />,
        label: 'Сохранено',
      }
    case 'error':
      return {
        className: 'border-destructive bg-destructive text-destructive-foreground',
        icon: <TriangleAlert className="h-3.5 w-3.5" />,
        label: 'Ошибка сохранения',
      }
    default:
      return null
  }
}

/**
 * Плавающий индикатор автосохранения: закреплён в правом нижнем углу и виден
 * при любой прокрутке. Появляется на время сохранения, показывает «Сохранено»
 * после успешного запроса и исчезает через пару секунд.
 * Монтируется один раз на уровне приложения (см. app/providers.tsx).
 */
export function SaveStatusIndicator(): JSX.Element {
  const status = useSaveStatus()
  const view = statusView(status)
  const visible = view !== null

  return (
    <div
      aria-live="polite"
      role="status"
      className={cn(
        'fixed bottom-4 right-4 z-50 flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium shadow-md transition-all duration-200',
        visible ? 'translate-y-0 opacity-100' : 'pointer-events-none translate-y-2 opacity-0',
        view?.className,
      )}
    >
      {view ? (
        <>
          {view.icon}
          {view.label}
        </>
      ) : null}
    </div>
  )
}
