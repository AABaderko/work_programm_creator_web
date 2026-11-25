import { describe, expect, it } from 'vitest'
import { formatDate, formatDateTime } from '@/shared/lib/date'

describe('formatDate', () => {
  it('выводит дату как dd.mm.yyyy', () => {
    expect(formatDate('2026-11-25')).toBe('25.11.2026')
    expect(formatDate('2026-11-25T03:32:10Z')).toBe('25.11.2026')
  })

  it('возвращает прочерк для пустого значения', () => {
    expect(formatDate(null)).toBe('—')
    expect(formatDate('')).toBe('—')
  })
})

describe('formatDateTime', () => {
  it('выводит дату и время как hh:mm dd.mm.yyyy', () => {
    expect(formatDateTime('2026-11-25T03:32:10Z')).toBe('03:32 25.11.2026')
  })

  it('возвращает прочерк для пустого или некорректного значения', () => {
    expect(formatDateTime(null)).toBe('—')
    expect(formatDateTime('не дата')).toBe('—')
  })
})
