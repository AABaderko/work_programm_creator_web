import { useCallback, useState } from 'react'

interface UseLocalStorageStateOptions<T> {
  /** Проверка сохранённого значения: при провале используется fallback. */
  validate?: (value: unknown) => value is T
}

function readStored<T>(key: string, fallback: T, validate?: (value: unknown) => value is T): T {
  try {
    const raw = window.localStorage.getItem(key)
    if (raw === null) {
      return fallback
    }
    const parsed: unknown = JSON.parse(raw)
    if (validate && !validate(parsed)) {
      return fallback
    }
    return parsed as T
  } catch {
    // Битый JSON, недоступный localStorage (приватный режим) — работаем с fallback
    return fallback
  }
}

/**
 * Состояние, сохраняемое в localStorage: после перезагрузки страницы
 * пользователь видит то же значение, что оставил до этого.
 * Повреждённое или не прошедшее валидацию значение заменяется fallback'ом.
 */
export function useLocalStorageState<T>(
  key: string,
  fallback: T,
  options: UseLocalStorageStateOptions<T> = {},
): [T, (value: T | ((prev: T) => T)) => void] {
  const { validate } = options
  const [state, setState] = useState<T>(() => readStored(key, fallback, validate))

  const setValue = useCallback(
    (value: T | ((prev: T) => T)) => {
      setState((prev) => {
        const next = typeof value === 'function' ? (value as (prev: T) => T)(prev) : value
        try {
          window.localStorage.setItem(key, JSON.stringify(next))
        } catch {
          // Переполнение или недоступный localStorage — состояние живёт только в памяти
        }
        return next
      })
    },
    [key],
  )

  return [state, setValue]
}
