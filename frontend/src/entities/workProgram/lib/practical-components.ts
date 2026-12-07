import type { PracticalComponent } from '@/entities/workProgram/types'

export const PRACTICAL_COMPONENTS: Array<{ code: PracticalComponent; label: string }> = [
  { code: 'self_study', label: 'Самостоятельная работа' },
  { code: 'theory', label: 'Теоретическое обучение' },
  { code: 'practice', label: 'Практические занятия' },
  { code: 'lab', label: 'Лабораторные работы' },
  { code: 'course_project', label: 'Курсовое проектирование' },
  { code: 'attestation', label: 'Промежуточная аттестация' },
]
