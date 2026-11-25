import { describe, expect, it } from 'vitest'
import { groupFromFileName } from '@/entities/educationalPlan/lib/group-from-file-name'

describe('groupFromFileName', () => {
  it('извлекает группу из имени файла .osf', () => {
    expect(groupFromFileName('000группа 956_название.osf')).toBe('956')
  })

  it('работает без учёта регистра и для .onf', () => {
    expect(groupFromFileName('ГРУППА Т-101.onf')).toBe('Т-101')
  })

  it('возвращает пустую строку, если группы в имени нет', () => {
    expect(groupFromFileName('план.osf')).toBe('')
  })
})
