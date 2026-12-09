import type { UpdateWorkProgramRequest, WorkProgramDetail } from '@/entities/workProgram/types'

export interface WorkProgramStepProps {
  detail: WorkProgramDetail
  save: (patch: UpdateWorkProgramRequest) => void
  reportErrors: (errors: string[]) => void
}

export const STEPS: Array<{ number: number; title: string; description: string }> = [
  { number: 1, title: 'Сверка данных', description: 'Дисциплина, специальность и ответственные' },
  { number: 2, title: 'Примерная программа', description: 'Загрузка файла и PDF-превью' },
  { number: 3, title: 'Коды компетенций', description: 'Умения и знания по компетенциям' },
  { number: 4, title: 'Объём часов', description: 'Максимум и практическая подготовка' },
  { number: 5, title: 'Тематический план', description: 'Темы, семестры и сверка часов' },
  {
    number: 6,
    title: 'Материально-техническое обеспечение',
    description: 'Аудитории учебного плана',
  },
  { number: 7, title: 'Печатные и электронные издания', description: 'Источники из справочника' },
  {
    number: 8,
    title: 'Контроль и оценка',
    description: 'Умения и знания: результаты, критерии, методы',
  },
]
