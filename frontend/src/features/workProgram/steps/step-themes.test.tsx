import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { StepThemes } from '@/features/workProgram/steps/step-themes'
import { describe, expect, it, vi } from 'vitest'

const competencies = [
  { id: 'c1', index: 'ОК 01', code: 1, name: 'Понимать основы' },
  { id: 'c2', index: 'ОК 02', code: 2, name: 'Работать с текстом' },
]

const detail: WorkProgramDetail = {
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
  current_step: 5,
  is_completed: false,
  verified: true,
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-02T10:00:00Z',
  has_docx: false,
  has_pdf: false,
  docx_file_name: null,
  pdf_file_name: null,
  discipline_semester_numbers: [],
  sample_program: null,
  hours: {
    total_max: 84,
    practice_total: 0,
    practical_components: [],
    attestation_type: null,
    attestation_type_locked: false,
    mandatory_diff_credits: false,
    attestation_rows: [],
    rows: [],
  },
  competency_rows: [],
  sections: [
    {
      id: 'section-1',
      semester: 1,
      title: 'Первый',
      position: 0,
      number: 1,
      total_hours: 100,
      practical_hours: 0,
      self_study_hours: 0,
      has_practical_lab: false,
      themes: [
        {
          id: 'theme-1',
          title: 'Слишком большая тема',
          content: null,
          total_hours: 100,
          competency_codes: [],
          position: 0,
          number: '1.1',
          effective_hours: 100,
          entries: [],
        },
      ],
    },
  ],
  auditorium_ids: [],
  editions: [],
  assessment_rows: [],
  responsible: [],
  competencies,
  discipline_total_hours: 84,
  discipline_semesters: [
    {
      number: 1,
      total_hours: 34,
      theory_hours: 12,
      practice_hours: 22,
      lab_hours: 0,
      self_study_hours: 0,
      individual_project_hours: 0,
    },
  ],
  validation_errors: [],
  generation_errors: [],
  samples_processing: false,
}

const withPractice: WorkProgramDetail = {
  ...detail,
  sections: [
    {
      id: 'section-1',
      semester: 1,
      title: 'Первый',
      position: 0,
      number: 1,
      total_hours: 10,
      practical_hours: 4,
      self_study_hours: 0,
      has_practical_lab: true,
      themes: [
        {
          id: 'theme-1',
          title: 'Введение',
          content: null,
          total_hours: 6,
          competency_codes: [],
          position: 0,
          number: '1.1',
          effective_hours: 10,
          entries: [
            {
              id: 'entry-practice',
              kind: 'practice',
              title: 'Задачи',
              hours: 4,
              position: 0,
              label: 'Практическая работа 1',
            },
          ],
        },
      ],
    },
  ],
}

const noKindHours: WorkProgramDetail = {
  ...withPractice,
  discipline_semesters: [
    {
      number: 1,
      total_hours: 34,
      theory_hours: 0,
      practice_hours: 0,
      lab_hours: 0,
      self_study_hours: 0,
      individual_project_hours: 0,
    },
  ],
}

const withEmptyNames: WorkProgramDetail = {
  ...withPractice,
  sections: [
    {
      id: 'section-1',
      semester: 1,
      title: '',
      position: 0,
      number: 1,
      total_hours: 2,
      practical_hours: 0,
      self_study_hours: 0,
      has_practical_lab: false,
      themes: [
        {
          id: 'theme-1',
          title: '',
          content: null,
          total_hours: 0,
          competency_codes: [],
          position: 0,
          number: '1.1',
          effective_hours: 2,
          entries: [
            {
              id: 'entry-lecture',
              kind: 'lecture',
              title: '',
              hours: 2,
              position: 0,
              label: 'Лекционное занятие',
            },
          ],
        },
      ],
    },
  ],
}

describe('StepThemes', () => {
  it('сообщает о превышении часов семестра и вида занятий', async () => {
    const reportErrors = vi.fn()
    render(<StepThemes detail={detail} save={vi.fn()} reportErrors={reportErrors} />)

    await waitFor(() => {
      expect(reportErrors).toHaveBeenCalledWith(
        expect.arrayContaining([
          'Семестр 1: указано 100 ч, а в плане 34 ч',
          'Семестр 1: превышены часы лекций — указано 100 ч, а в плане 12 ч',
        ]),
      )
    })
    // Панель ошибок отображается рядом с блоком «Всего задано».
    const alert = screen.getByRole('alert')
    expect(alert).toHaveTextContent('Исправьте ошибки этапа')
    expect(alert).toHaveTextContent('превышены часы лекций')
    const row = alert.parentElement
    expect(row?.textContent).toContain('Всего задано: 100 ч из 84 ч')
  })

  it('показывает раздел, тему, подпись работы, остатки часов и итоговые строки', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByText('Раздел 1.')).toBeInTheDocument()
    expect(screen.getByText('Тема 1.1')).toBeInTheDocument()
    expect(screen.getByText('Практическая работа 1')).toBeInTheDocument()
    expect(
      screen.getByText('Осталось распределить: лекции 6 ч · практические 18 ч'),
    ).toBeInTheDocument()
    // «Содержание» — одна строка внутри темы, показывает часы темы.
    const contentRow = screen.getByText('Содержание').closest('tr')
    expect(contentRow).toHaveTextContent('10')
    expect(
      screen.getByText('В том числе практических занятий и лабораторных работ'),
    ).toBeInTheDocument()
    expect(screen.getByText('Всего задано: 10 ч из 84 ч')).toBeInTheDocument()
  })

  it('часы семестра не задваиваются при нескольких разделах в семестре', () => {
    const twoSections: WorkProgramDetail = {
      ...withPractice,
      sections: [
        ...withPractice.sections,
        {
          id: 'section-2',
          semester: 1,
          title: 'Второй',
          position: 1,
          number: 2,
          total_hours: 4,
          practical_hours: 0,
          self_study_hours: 0,
          has_practical_lab: false,
          themes: [
            {
              id: 'theme-2',
              title: 'Ещё тема',
              content: null,
              total_hours: 0,
              competency_codes: [],
              position: 0,
              number: '2.1',
              effective_hours: 4,
              entries: [
                {
                  id: 'entry-lecture',
                  kind: 'lecture',
                  title: 'Лекция',
                  hours: 4,
                  position: 0,
                  label: 'Лекционное занятие',
                },
              ],
            },
          ],
        },
      ],
    }
    render(<StepThemes detail={twoSections} save={vi.fn()} reportErrors={vi.fn()} />)

    // 10 + 4 часа по темам семестра 1 — без задвоения суммы семестра.
    expect(screen.getByText('Задано по темам: 14 ч из 84 ч')).toBeInTheDocument()
    expect(screen.getByText('Семестр 1: 14 ч из 34 ч')).toBeInTheDocument()
  })

  it('кнопка распределения часов находится вне таблицы', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    const button = screen.getByRole('button', { name: /Распределить оставшиеся часы/ })
    expect(button.closest('table')).toBeNull()
  })

  it('показывает распределяемые часы с учётом оставшихся видов работ', () => {
    const withRemaining: WorkProgramDetail = {
      ...withPractice,
      hours: {
        ...withPractice.hours,
        rows: [
          { key: 'consultations', label: 'Консультации', hours: 6 },
          { key: 'attestation', label: 'Промежуточная аттестация', hours: 6 },
        ],
      },
    }
    render(<StepThemes detail={withRemaining} save={vi.fn()} reportErrors={vi.fn()} />)

    // 84 всего − 12 на консультации и аттестацию = 72 часа, которые можно задать темам.
    expect(screen.getByText('Задано по темам: 10 ч из 72 ч')).toBeInTheDocument()
  })

  it('показывает промежуточную аттестацию, разбитую по типам учебного плана', () => {
    const withSplit: WorkProgramDetail = {
      ...withPractice,
      hours: {
        ...withPractice.hours,
        rows: [{ key: 'attestation', label: 'Промежуточная аттестация', hours: 12 }],
        attestation_rows: [
          { key: 'attestation_1', label: 'Промежуточная аттестация (Экзамен)', hours: 6 },
          {
            key: 'attestation_3',
            label: 'Промежуточная аттестация (Дифференцированный зачет)',
            hours: 6,
          },
        ],
      },
    }
    render(<StepThemes detail={withSplit} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByText('Промежуточная аттестация (Экзамен)')).toBeInTheDocument()
    expect(
      screen.getByText('Промежуточная аттестация (Дифференцированный зачет)'),
    ).toBeInTheDocument()
    // 84 всего − 12 на аттестацию по типам = 72 часа, которые можно задать темам.
    expect(screen.getByText('Задано по темам: 10 ч из 72 ч')).toBeInTheDocument()
  })

  it('компетенции-переключатели: по умолчанию все выбраны, клик убирает код', async () => {
    const save = vi.fn()
    render(<StepThemes detail={withPractice} save={save} reportErrors={vi.fn()} />)

    expect(screen.getByRole('button', { name: 'ОК 01' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('button', { name: 'ОК 02' })).toHaveAttribute('aria-pressed', 'true')

    fireEvent.click(screen.getByRole('button', { name: 'ОК 02' }))

    expect(screen.getByRole('button', { name: 'ОК 02' })).toHaveAttribute('aria-pressed', 'false')
    await waitFor(() => {
      const payload = save.mock.calls.at(-1)?.[0]
      expect(payload?.sections?.[0]?.themes?.[0]?.competency_codes).toEqual(['ОК 01'])
    })
  })

  it('запрещает добавление занятия, если часы по видам не заданы', () => {
    render(<StepThemes detail={noKindHours} save={vi.fn()} reportErrors={vi.fn()} />)

    const addEntryButton = screen.getByRole('button', { name: 'Добавить занятие' })
    expect(addEntryButton).toBeDisabled()
    expect(addEntryButton).toHaveAttribute('title', 'Нет свободных часов по видам занятий')
  })

  it('предупреждает о несовпадении часов и блокирует формирование', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByText(/Не хватает 74 ч/)).toBeInTheDocument()
  })

  it('предупреждает, что поля без названия не сохранятся', async () => {
    const reportErrors = vi.fn()
    render(<StepThemes detail={withEmptyNames} save={vi.fn()} reportErrors={reportErrors} />)

    // Три подсказки у полей; те же ошибки продублированы панелью ниже.
    expect(screen.getAllByText('Не сохранится без названия')).toHaveLength(3)
    expect(screen.getByRole('alert')).toHaveTextContent('Раздел без названия не сохранится')
    await waitFor(() => {
      expect(reportErrors).toHaveBeenCalledWith(
        expect.arrayContaining([
          'Раздел без названия не сохранится — добавьте текст',
          'Тема без названия не сохранится — добавьте текст',
          'Занятие без названия не сохранится — добавьте текст',
        ]),
      )
    })
  })

  it('не сохраняет поля без названия', async () => {
    const save = vi.fn()
    render(<StepThemes detail={withEmptyNames} save={save} reportErrors={vi.fn()} />)

    fireEvent.click(screen.getByRole('button', { name: 'Тема ниже' }))

    await waitFor(() => {
      const calls = save.mock.calls.map((call) => call[0])
      expect(calls.every((payload) => payload?.sections?.length === 0)).toBe(true)
    })
  })

  it('тему можно свернуть и развернуть', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByText('Практическая работа 1')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Свернуть тему' }))
    expect(screen.queryByText('Практическая работа 1')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Развернуть тему' }))
    expect(screen.getByText('Практическая работа 1')).toBeInTheDocument()
  })

  it('раздел можно свернуть и развернуть', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByLabelText('Название темы')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Свернуть раздел' }))
    expect(screen.queryByLabelText('Название темы')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Развернуть раздел' }))
    expect(screen.getByLabelText('Название темы')).toBeInTheDocument()
  })

  it('кнопка распределения заблокирована без свободных часов', () => {
    render(<StepThemes detail={noKindHours} save={vi.fn()} reportErrors={vi.fn()} />)

    const button = screen.getByRole('button', { name: /Распределить оставшиеся часы/ })
    expect(button).toBeDisabled()
    expect(button).toHaveAttribute('title', 'Нет часов для распределения')
  })

  it('у занятий есть кнопки передвижения', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByRole('button', { name: 'Занятие выше' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Занятие ниже' })).toBeInTheDocument()
  })
})

describe('StepThemes: кнопки добавления', () => {
  it('раздел, тема и занятие добавляются скрытыми кнопками с подсказками', () => {
    render(<StepThemes detail={withPractice} save={vi.fn()} reportErrors={vi.fn()} />)

    const addSection = screen.getByRole('button', { name: 'Добавить раздел' })
    expect(addSection).toHaveAttribute('title', 'Добавить раздел в семестр')

    const addTheme = screen.getByRole('button', { name: 'Добавить тему' })
    expect(addTheme).toHaveAttribute('title', 'Добавить тему в раздел')

    const addEntry = screen.getByRole('button', { name: 'Добавить занятие' })
    expect(addEntry).toHaveAttribute('title', 'Добавить занятие')
  })
})
