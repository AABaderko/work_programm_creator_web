import { beforeEach, describe, expect, it } from 'vitest'
import {
  clearPageError,
  describePageError,
  getLastPageError,
  recordPageError,
} from '@/shared/lib/page-error'

describe('page-error', () => {
  beforeEach(() => {
    clearPageError()
  })

  it('запоминает текст ошибки, стек и адрес страницы', () => {
    recordPageError(new TypeError('Cannot read properties of undefined'))

    const snapshot = getLastPageError()
    expect(snapshot).not.toBeNull()
    expect(snapshot?.message).toContain('TypeError')
    expect(snapshot?.details).toContain('Cannot read properties of undefined')
    expect(snapshot?.pageUrl).toBe(
      `${window.location.pathname}${window.location.search}${window.location.hash}`,
    )
  })

  it('приводит строку и объект к читаемому тексту', () => {
    expect(describePageError('network failed')).toBe('network failed')
    expect(describePageError({ code: 500 })).toBe('{"code":500}')
  })
})
