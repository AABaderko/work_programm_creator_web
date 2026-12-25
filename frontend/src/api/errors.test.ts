import type { AxiosError } from 'axios'
import { describe, expect, it } from 'vitest'
import { getAllowedHoursFromError, getErrorMessage } from './errors'

function axiosErrorWith(detail: unknown): AxiosError {
  return {
    isAxiosError: true,
    message: 'Request failed with status code 422',
    response: {
      data: { detail },
      status: 422,
      statusText: 'Unprocessable Entity',
      headers: {},
      config: {},
    },
  } as unknown as AxiosError
}

describe('getErrorMessage', () => {
  it('берёт message из структурированной детали', () => {
    const error = axiosErrorWith({ message: 'Превышены часы темы', allowed_hours: 8 })

    expect(getErrorMessage(error, 'упс')).toBe('Превышены часы темы')
  })

  it('строковая деталь возвращается как раньше', () => {
    expect(getErrorMessage(axiosErrorWith('КТП не найден'), 'упс')).toBe('КТП не найден')
  })

  it('для прочих ошибок используется fallback', () => {
    expect(getErrorMessage(new Error('boom'), 'упс')).toBe('упс')
  })
})

describe('getAllowedHoursFromError', () => {
  it('возвращает допустимое значение часов из ошибки', () => {
    const error = axiosErrorWith({ message: 'Превышены часы темы', allowed_hours: 8 })

    expect(getAllowedHoursFromError(error)).toBe(8)
  })

  it('null, если в детали нет допустимого значения', () => {
    expect(getAllowedHoursFromError(axiosErrorWith('текст'))).toBeNull()
  })

  it('null, если это не ошибка API', () => {
    expect(getAllowedHoursFromError(new Error('boom'))).toBeNull()
  })
})
