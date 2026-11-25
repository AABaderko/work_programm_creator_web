import { describe, expect, it } from 'vitest'
import { sectionLabel } from '@/shared/lib/section-label'
describe('sectionLabel', () => {
  it('places the index before the full name', () => {
    expect(sectionLabel('ОП', 'ОБЩЕОБРАЗОВАТЕЛЬНАЯ ПОДГОТОВКА')).toBe(
      'ОП ОБЩЕОБРАЗОВАТЕЛЬНАЯ ПОДГОТОВКА',
    )
  })
  it('keeps the name when the index is empty', () => {
    expect(sectionLabel('', 'Раздел')).toBe('Раздел')
  })
})
