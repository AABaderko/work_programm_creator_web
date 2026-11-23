import axios from 'axios'

interface ErrorDetail {
  detail?: string | Array<{ msg?: string; loc?: Array<string | number> }>
}

/** Приводит ошибку API к читаемому сообщению для toast/формы. */
export function getErrorMessage(error: unknown, fallback = 'Не удалось выполнить запрос'): string {
  if (axios.isAxiosError<ErrorDetail>(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const messages = detail.map((item) => item.msg).filter((msg): msg is string => Boolean(msg))
      if (messages.length > 0) return messages.join('; ')
    }
    if (error.message === 'Network Error') return 'Нет связи с сервером'
  }
  return fallback
}
