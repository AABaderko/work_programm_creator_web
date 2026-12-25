import axios from 'axios'

interface ErrorDetail {
  detail?:
    | string
    | { message?: string; allowed_hours?: number }
    | Array<{ msg?: string; loc?: Array<string | number> }>
}

/** Причина ошибки API в текст для toast/интерфейса. */
export function getErrorMessage(error: unknown, fallback = 'Не удалось выполнить запрос'): string {
  if (axios.isAxiosError<ErrorDetail>(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
      if (typeof detail.message === 'string') return detail.message
    }
    if (Array.isArray(detail)) {
      const messages = detail.map((item) => item.msg).filter((msg): msg is string => Boolean(msg))
      if (messages.length > 0) return messages.join('; ')
    }
    if (error.message === 'Network Error') return 'Нет связи с сервером'
  }
  return fallback
}

/**
 * Допустимое значение часов из ошибки валидации: сервер возвращает
 * `allowed_hours`, чтобы клиент заменил введённое число на разрешённое.
 */
export function getAllowedHoursFromError(error: unknown): number | null {
  if (axios.isAxiosError<ErrorDetail>(error)) {
    const detail = error.response?.data?.detail
    if (
      detail &&
      typeof detail === 'object' &&
      !Array.isArray(detail) &&
      typeof detail.allowed_hours === 'number' &&
      Number.isFinite(detail.allowed_hours)
    ) {
      return detail.allowed_hours
    }
  }
  return null
}
