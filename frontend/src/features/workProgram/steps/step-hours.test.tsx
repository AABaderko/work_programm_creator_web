import { render, screen, within } from '@testing-library/react'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { StepHours } from '@/features/workProgram/steps/step-hours'
import { describe, expect, it, vi } from 'vitest'

function detail(
  rows: WorkProgramDetail['hours']['rows'],
  hoursPatch: Partial<WorkProgramDetail['hours']> = {},
): WorkProgramDetail {
  return {
    id: 'wp-1',
    plan_id: 'plan-1',
    discipline_id: 'disc-1',
    created_by_id: 'user-1',
    created_by_name: 'Иванов Иван',
    year_begin: 2026,
    group_name: '956',
    spec_code: '09.02.06',
    spec_name: 'Сетевое и системное администрирование',
    discipline_index: 'ОП.01',
    discipline_name: 'Русский язык',
    current_step: 4,
    is_completed: false,
    verified: true,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-02T10:00:00Z',
    has_docx: false,
    has_pdf: false,
    docx_file_name: null,
    pdf_file_name: null,
    sample_program: null,
    hours: {
      total_max: 84,
      practice_total: 0,
      practical_components: [],
      attestation_type: null,
      attestation_type_locked: false,
      rows,
      ...hoursPatch,
    },
    competency_rows: [],
    sections: [],
    auditorium_ids: [],
    editions: [],
    assessment_rows: [],
    responsible: [],
    competencies: [],
    discipline_total_hours: 84,
    discipline_semesters: [],
    validation_errors: [],
    generation_errors: [],
    samples_processing: false,
  }
}

const courseRows: WorkProgramDetail['hours']['rows'] = [
  { key: 'theory', label: 'Теоретическое обучение', hours: 40 },
  { key: 'course_project', label: 'Курсовое проектирование', hours: 10 },
]

describe('StepHours', () => {
  it('показывает строки часов в едином порядке, аттестация последняя', () => {
    // Строки приходят в случайном порядке — порядок задаёт компонент.
    render(
      <StepHours
        detail={detail([
          { key: 'self_study', label: 'Самостоятельная работа', hours: 12 },
          { key: 'attestation', label: 'Промежуточная аттестация', hours: 6 },
          { key: 'lab', label: 'Лабораторные работы', hours: 8 },
          { key: 'theory', label: 'Теоретическое обучение', hours: 40 },
          { key: 'course_project', label: 'Курсовое проектирование', hours: 10 },
          { key: 'practice', label: 'Практические занятия', hours: 20 },
        ])}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    const rowTexts = within(screen.getByRole('table'))
      .getAllByRole('row')
      .map((row) => row.textContent ?? '')

    expect(rowTexts).toEqual([
      expect.stringContaining('Вид учебной работы'),
      expect.stringContaining('Объем образовательной программы учебной дисциплины'),
      expect.stringContaining('В том числе в форме практической подготовки'),
      expect.stringContaining('в т.ч.:'),
      expect.stringContaining('Теоретическое обучение'),
      expect.stringContaining('Практические занятия'),
      expect.stringContaining('Лабораторные работы'),
      expect.stringContaining('Курсовое проектирование'),
      expect.stringContaining('Самостоятельная работа'),
      expect.stringContaining('Промежуточная аттестация'),
    ])
  })

  it('блокирует тип аттестации, заданный учебным планом', () => {
    render(
      <StepHours
        detail={detail(courseRows, {
          attestation_type: 'работа',
          attestation_type_locked: true,
        })}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.getByRole('combobox')).toBeDisabled()
    expect(screen.getByText('Тип задан учебным планом и не редактируется.')).toBeInTheDocument()
  })

  it('разрешает выбирать тип, если в плане его нет', () => {
    render(
      <StepHours
        detail={detail(courseRows, { attestation_type_locked: false })}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.getByRole('combobox')).toBeEnabled()
    expect(
      screen.getByText('В учебном плане тип не указан — выберите его вручную.'),
    ).toBeInTheDocument()
  })
})
