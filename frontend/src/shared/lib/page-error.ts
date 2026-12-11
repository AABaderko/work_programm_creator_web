/** Последняя ошибка на странице: используется автоформой обратной связи. */

export interface PageErrorSnapshot {
  message: string
  details: string
  pageUrl: string
  pageTitle: string
  occurredAt: string
}

const MAX_DETAILS_LENGTH = 9500

/** Событие «открыть форму обратной связи» (например, из fallback ошибки). */
export const OPEN_FEEDBACK_EVENT = 'feedback:open'

let lastError: PageErrorSnapshot | null = null
const listeners = new Set<() => void>()

function currentPageUrl(): string {
  if (typeof window === 'undefined') return ''
  return `${window.location.pathname}${window.location.search}${window.location.hash}`
}

function currentPageTitle(): string {
  if (typeof document === 'undefined') return ''
  return document.title
}

function errorMessage(error: unknown): string {
  if (error instanceof Error) return `${error.name}: ${error.message}`
  if (typeof error === 'string') return error
  if (typeof error === 'object' && error !== null) {
    try {
      return JSON.stringify(error)
    } catch {
      return String(error)
    }
  }
  return String(error)
}

/** Читаемый текст ошибки со стеком (для поля «Текст ошибки»). */
export function describePageError(error: unknown): string {
  if (error instanceof Error) {
    return [errorMessage(error), error.stack].filter(Boolean).join('\n')
  }
  return errorMessage(error)
}

/** Запомнить ошибку страницы и оповестить подписчиков. */
export function recordPageError(error: unknown): void {
  if (error === null || error === undefined) return
  const details = describePageError(error).slice(0, MAX_DETAILS_LENGTH)
  lastError = {
    message: errorMessage(error),
    details,
    pageUrl: currentPageUrl(),
    pageTitle: currentPageTitle(),
    occurredAt: new Date().toISOString(),
  }
  for (const listener of listeners) listener()
}

export function getLastPageError(): PageErrorSnapshot | null {
  return lastError
}

/** Очистить запомненную ошибку (например, после успешной отправки). */
export function clearPageError(): void {
  lastError = null
  for (const listener of listeners) listener()
}

/** Подписка на новые ошибки для React-компонентов. */
export function subscribePageErrors(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}
