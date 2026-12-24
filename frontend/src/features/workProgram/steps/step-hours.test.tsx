import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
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
      mandatory_diff_credits: false,
      attestation_rows: [],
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
    discipline_semester_numbers: [],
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

  it('блокирует вид работы, заданный учебным планом', () => {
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
    expect(screen.getByText('Вид задан учебным планом и не редактируется.')).toBeInTheDocument()
    // Строка курсового проектирования без рамки.
    expect(screen.getByText('Курсовая работа').closest('tr')).not.toHaveClass('border-2')
  })

  it('разрешает выбирать вид работы, если в плане его нет', () => {
    render(
      <StepHours
        detail={detail(courseRows, { attestation_type_locked: false })}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.getByRole('combobox')).toBeEnabled()
    expect(
      screen.getByText(
        'В учебном плане вид не указан — выберите его в строке «Курсовое проектирование» таблицы выше.',
      ),
    ).toBeInTheDocument()
  })

  it('выбор в строке курсового проектирования сохраняет вид работы', async () => {
    const save = vi.fn()
    render(
      <StepHours
        detail={detail(courseRows, { attestation_type_locked: false })}
        save={save}
        reportErrors={vi.fn()}
      />,
    )

    fireEvent.click(screen.getByRole('combobox'))
    fireEvent.click(screen.getByRole('option', { name: 'Курсовой проект' }))

    await waitFor(() => {
      expect(save).toHaveBeenCalledWith(
        expect.objectContaining({ hours: expect.objectContaining({ attestation_type: 'проект' }) }),
      )
    })
  })

  it('показывает промежуточную аттестацию, разбитую по типам учебного плана', () => {
    render(
      <StepHours
        detail={detail(
          [
            { key: 'theory', label: 'Теоретическое обучение', hours: 40 },
            { key: 'attestation', label: 'Промежуточная аттестация', hours: 12 },
          ],
          {
            attestation_rows: [
              {
                key: 'attestation_1',
                label: 'Промежуточная аттестация (Экзамен)',
                hours: 6,
                moved_from: [],
              },
              {
                key: 'attestation_3',
                label: 'Промежуточная аттестация (Дифференцированный зачет)',
                hours: 6,
                moved_from: ['лекций'],
              },
            ],
          },
        )}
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
      expect.stringContaining('Промежуточная аттестация (Экзамен)'),
      expect.stringContaining('Промежуточная аттестация (Дифференцированный зачет)'),
    ])
    // Строки аттестации без рамки.
    const attestationRow = screen
      .getByText('Промежуточная аттестация (Дифференцированный зачет)')
      .closest('tr')
    expect(attestationRow).not.toHaveClass('border-2')
  })

  it('помечает аттестацию, перенесенную из лекций, знаком без рамки', () => {
    render(
      <StepHours
        detail={detail(
          [
            { key: 'theory', label: 'Теоретическое обучение', hours: 28 },
            { key: 'attestation', label: 'Промежуточная аттестация', hours: 2 },
          ],
          {
            attestation_rows: [
              {
                key: 'attestation_3',
                label: 'Промежуточная аттестация (Дифференцированный зачет)',
                hours: 2,
                moved_from: ['лекций'],
              },
            ],
          },
        )}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    const mark = screen.getByText('*', { selector: 'span[title]' })
    expect(mark).toHaveAttribute(
      'title',
      'Часы перенесены из лекций в счет дифференцированного зачета',
    )
    expect(
      screen.getByText(/Часы перенесены из лекций в счет дифференцированного зачета/),
    ).toBeInTheDocument()
  })

  it('показывает источник практических занятий в подсказке', () => {
    render(
      <StepHours
        detail={detail(
          [
            { key: 'practice', label: 'Практические занятия', hours: 28 },
            { key: 'attestation', label: 'Промежуточная аттестация', hours: 2 },
          ],
          {
            attestation_rows: [
              {
                key: 'attestation_3',
                label: 'Промежуточная аттестация (Дифференцированный зачет)',
                hours: 2,
                moved_from: ['практических занятий'],
              },
            ],
          },
        )}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.getByText('*', { selector: 'span[title]' })).toHaveAttribute(
      'title',
      'Часы перенесены из практических занятий в счет дифференцированного зачета',
    )
  })

  it('не показывает знак, если часы аттестации указаны в плане', () => {
    render(
      <StepHours
        detail={detail(
          [
            { key: 'theory', label: 'Теоретическое обучение', hours: 40 },
            { key: 'attestation', label: 'Промежуточная аттестация', hours: 12 },
          ],
          {
            attestation_rows: [
              {
                key: 'attestation_1',
                label: 'Промежуточная аттестация (Экзамен)',
                hours: 6,
                moved_from: [],
              },
              {
                key: 'attestation_2',
                label: 'Промежуточная аттестация (Зачет)',
                hours: 6,
                moved_from: [],
              },
            ],
          },
        )}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.queryByText('*', { selector: 'span[title]' })).toBeNull()
  })
})
