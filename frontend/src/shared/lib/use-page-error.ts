import { useSyncExternalStore } from 'react'
import {
  getLastPageError,
  subscribePageErrors,
  type PageErrorSnapshot,
} from '@/shared/lib/page-error'

/** Подписка на последнюю ошибку страницы. */
export function usePageError(): PageErrorSnapshot | null {
  return useSyncExternalStore(subscribePageErrors, getLastPageError, () => null)
}
