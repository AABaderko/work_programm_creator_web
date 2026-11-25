import { competencyFormSchema } from '@/entities/competency/schema'

describe('competencyFormSchema', () => {
  it('принимает целый положительный уникальный номер', () => {
    const result = competencyFormSchema.safeParse({
      code: '10',
      index: 'ОК 10',
      name: 'Работать в команде',
    })
    expect(result.success).toBe(true)
  })

  it('отвергает дробный и нечисловой уникальный номер', () => {
    for (const code of ['1.5', 'abc', '0']) {
      expect(
        competencyFormSchema.safeParse({ code, index: 'ОК', name: 'Компетенция' }).success,
      ).toBe(false)
    }
  })
})
