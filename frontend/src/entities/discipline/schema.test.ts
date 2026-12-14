import { describe, expect, it } from 'vitest'
import {
  DISCIPLINE_HOUR_FIELDS,
  disciplineFormSchemaForSections,
} from '@/entities/discipline/schema'
import { isProfessionalTrainingSection } from '@/entities/planSection/schema'

const baseValues = {
  section_id: '',
  index: '',
  name: 'Дисциплина',
  total_hours: '100',
  self_study_hours: '',
  consultation_hours: '',
  mandatory_hours: '',
  theory_hours: '',
  practice_hours: '',
  lab_hours: '',
  seminar_hours: '',
  individual_hours: '',
  group_hours: '',
  course_project_hours: '',
  attestation_hours: '',
  project_hours: '',
  variative_hours: '',
}

describe('isProfessionalTrainingSection', () => {
  it('узнаёт «ПРОФЕССИОНАЛЬНУЮ ПОДГОТОВКУ» и её подразделы', () => {
    expect(isProfessionalTrainingSection({ number: 5, group_code: null })).toBe(true)
    expect(isProfessionalTrainingSection({ number: 9, group_code: 5 })).toBe(true)
    // Подраздел без кода базового раздела относится к последнему базовому — ПП.
    expect(isProfessionalTrainingSection({ number: 3002, group_code: 9 })).toBe(true)
  })

  it('отклоняет разделы вне «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ»', () => {
    expect(isProfessionalTrainingSection({ number: 2, group_code: null })).toBe(false)
    expect(isProfessionalTrainingSection({ number: 3001, group_code: 2 })).toBe(false)
  })
})

describe('disciplineFormSchemaForSections', () => {
  const professional = new Set(['11111111-1111-4111-8111-111111111111'])
  const other = '22222222-2222-4222-8222-222222222222'
  const schema = disciplineFormSchemaForSections(professional)

  it('принимает вариативную часть у раздела «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ»', () => {
    const result = schema.safeParse({
      ...baseValues,
      section_id: '11111111-1111-4111-8111-111111111111',
      variative_hours: '40',
    })
    expect(result.success).toBe(true)
  })

  it('запрещает вариативную часть у других разделов', () => {
    const result = schema.safeParse({
      ...baseValues,
      section_id: other,
      variative_hours: '40',
    })
    expect(result.success).toBe(false)
    if (!result.success) {
      const issue = result.error.issues.find((item) => item.path[0] === 'variative_hours')
      expect(issue?.message).toContain('ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА')
    }
  })

  it('пропускает пустую вариативную часть у любых разделов', () => {
    const result = schema.safeParse({ ...baseValues, section_id: other })
    expect(result.success).toBe(true)
  })

  it('описывает поле «Вариативная часть» среди часовых полей', () => {
    expect(DISCIPLINE_HOUR_FIELDS.some((field) => field.name === 'variative_hours')).toBe(true)
  })
})
