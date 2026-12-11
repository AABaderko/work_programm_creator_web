import { Component, type ErrorInfo, type ReactNode } from 'react'
import { OPEN_FEEDBACK_EVENT, recordPageError } from '@/shared/lib/page-error'
import { Button } from '@/shared/ui/button'

interface PageErrorBoundaryProps {
  children: ReactNode
  /** При смене ключа (например, маршрута) ошибка сбрасывается. */
  resetKey: string
}

interface PageErrorBoundaryState {
  error: Error | null
}

/** Ловит ошибки рендера страницы, чтобы предложить отправить обратную связь. */
export class PageErrorBoundary extends Component<PageErrorBoundaryProps, PageErrorBoundaryState> {
  state: PageErrorBoundaryState = { error: null }

  static getDerivedStateFromError(error: Error): PageErrorBoundaryState {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    const enriched = new Error(error.message)
    enriched.name = error.name
    enriched.stack = [error.stack, info.componentStack].filter(Boolean).join('\n')
    recordPageError(enriched)
  }

  componentDidUpdate(previous: PageErrorBoundaryProps): void {
    if (previous.resetKey !== this.props.resetKey && this.state.error) {
      this.setState({ error: null })
    }
  }

  render(): ReactNode {
    if (!this.state.error) return this.props.children

    return (
      <div className="space-y-4 rounded-md border border-destructive/50 p-6">
        <div>
          <h2 className="text-lg font-semibold text-destructive">На странице произошла ошибка</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Текст ошибки уже подставлен в форму обратной связи. Откройте её внизу навигации или
            нажмите кнопку ниже — администратор увидит страницу и описание ошибки.
          </p>
          <p className="mt-2 break-words text-xs text-muted-foreground">
            {this.state.error.message}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            onClick={() => window.dispatchEvent(new Event(OPEN_FEEDBACK_EVENT))}
          >
            Сообщить об ошибке
          </Button>
          <Button type="button" variant="outline" onClick={() => this.setState({ error: null })}>
            Попробовать снова
          </Button>
        </div>
      </div>
    )
  }
}
