import { useEffect } from 'react'
import { recordPageError } from '@/shared/lib/page-error'

/** Слушает необработанные ошибки браузера и запоминает их для автоформы. */
export function PageErrorListener(): null {
  useEffect(() => {
    const handleError = (event: ErrorEvent): void => {
      recordPageError(event.error ?? event.message)
    }
    const handleRejection = (event: PromiseRejectionEvent): void => {
      recordPageError(event.reason)
    }

    window.addEventListener('error', handleError)
    window.addEventListener('unhandledrejection', handleRejection)
    return () => {
      window.removeEventListener('error', handleError)
      window.removeEventListener('unhandledrejection', handleRejection)
    }
  }, [])

  return null
}
