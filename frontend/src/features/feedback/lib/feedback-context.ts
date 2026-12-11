import type { FeedbackFormValues } from '@/entities/feedback/schema'
import { getLastPageError } from '@/shared/lib/page-error'

/** Текущий адрес страницы без домена: путь, query и hash. */
export function currentPageUrl(): string {
  if (typeof window === 'undefined') return ''
  return `${window.location.pathname}${window.location.search}${window.location.hash}`.slice(
    0,
    1000,
  )
}

export function currentPageTitle(): string {
  if (typeof document === 'undefined') return ''
  return document.title.slice(0, 300)
}

/**
 * Значения автоформы: страница и заголовок подставляются всегда,
 * тип и текст ошибки — если на этой странице зафиксирована ошибка.
 */
export function buildFeedbackDefaults(): FeedbackFormValues {
  const pageUrl = currentPageUrl()
  const error = getLastPageError()
  const errorOnThisPage = error && error.pageUrl === pageUrl ? error : null

  return {
    type: errorOnThisPage ? 'error' : 'question',
    page_url: pageUrl,
    page_title: currentPageTitle(),
    message: '',
    error_details: errorOnThisPage ? errorOnThisPage.details : '',
  }
}
