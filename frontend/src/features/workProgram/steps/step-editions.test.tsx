import { fireEvent, render, screen, within } from '@testing-library/react'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { StepEditions } from '@/features/workProgram/steps/step-editions'
import { describe, expect, it, vi } from 'vitest'

const publications = [
  {
    id: 'pub-1',
    kind: 'normative',
    language: 'ru',
    title: 'ГОСТ Р 7.0.100-2018',
    authors: '',
    title_info: '',
    responsibility: '',
    edition_info: '',
    place: 'Москва',
    publisher: '',
    year: 2018,
    pages: '',
    physical_info: '',
    series: '',
    series_issn: '',
    notes: '',
    isbn: '',
    container_title: '',
    issue: '',
    url: '',
    created_by_id: null,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    reference: 'ГОСТ Р 7.0.100-2018. — Москва, 2018. — Текст : непосредственный',
  },
  {
    id: 'pub-2',
    kind: 'book',
    language: 'ru',
    title: 'Русский язык',
    authors: 'Иванов И. И.',
    title_info: 'учебник',
    responsibility: '',
    edition_info: '',
    place: 'Москва',
    publisher: 'Наука',
    year: 2020,
    pages: '400',
    physical_info: '',
    series: '',
    series_issn: '',
    notes: '',
    isbn: '',
    container_title: '',
    issue: '',
    url: '',
    created_by_id: 'user-1',
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    reference: 'Иванов И. И. Русский язык : учебник. — Москва : Наука, 2020. — 400 с.',
  },
  {
    id: 'pub-3',
    kind: 'electronic',
    language: 'ru',
    title: 'Портал',
    authors: '',
    title_info: '',
    responsibility: '',
    edition_info: '',
    place: '',
    publisher: 'Колледж',
    year: 2026,
    pages: '',
    physical_info: '',
    series: '',
    series_issn: '',
    notes: '',
    isbn: '',
    container_title: '',
    issue: '',
    url: 'https://portal.example.com',
    created_by_id: null,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    reference: 'Портал. — Колледж, 2026. — Текст : электронный. — URL: https://portal.example.com',
  },
] as const

vi.mock('@/entities/publication/hooks', () => ({
  usePublicationsQuery: () => ({
    data: { items: [...publications], total: publications.length },
    isPending: false,
  }),
  useCreatePublicationMutation: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
  useUpdatePublicationMutation: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
  useDeletePublicationMutation: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
}))

type TestEdition = {
  publication_id: string
  access_date: string | null
  category?: 'main' | 'additional'
}

function detail(editions: TestEdition[] = []) {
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
    current_step: 7,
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
      rows: [],
    },
    competency_rows: [],
    sections: [],
    auditorium_ids: [],
    editions,
    assessment_rows: [],
    responsible: [],
    competencies: [],
    discipline_total_hours: 84,
    discipline_semester_numbers: [],
    validation_errors: [],
    generation_errors: [],
  } as unknown as WorkProgramDetail
}

function renderStep(editions: TestEdition[] = [], save = vi.fn(), reportErrors = vi.fn()) {
  render(<StepEditions detail={detail(editions)} save={save} reportErrors={reportErrors} />)
  return { save, reportErrors }
}

function group(title: 'Основные источники' | 'Дополнительные источники') {
  return within(screen.getByRole('region', { name: title }))
}

describe('StepEditions', () => {
  it('показывает группы основных и дополнительных источников раздельно', () => {
    renderStep([
      { publication_id: 'pub-2', access_date: null, category: 'main' },
      { publication_id: 'pub-3', access_date: null, category: 'additional' },
    ])

    const main = group('Основные источники')
    expect(main.getByText(/Русский язык : учебник/)).toBeInTheDocument()
    expect(main.queryByText(/Портал\./)).not.toBeInTheDocument()
    expect(main.getByText('Выбрано источников: 1')).toBeInTheDocument()

    const additional = group('Дополнительные источники')
    expect(additional.getByText(/Портал\./)).toBeInTheDocument()
    expect(additional.getByText('Выбрано источников: 1')).toBeInTheDocument()
  })

  it('дополнительная группа начинается пустой', () => {
    renderStep([{ publication_id: 'pub-2', access_date: null, category: 'main' }])

    const additional = group('Дополнительные источники')
    expect(
      additional.getByText('Дополнительные источники не прикреплены. Нажмите «Добавить источник».'),
    ).toBeInTheDocument()
    expect(additional.getByText('Выбрано источников: 0')).toBeInTheDocument()
  })

  it('открепляет источник по крестику', () => {
    const { save } = renderStep([
      { publication_id: 'pub-1', access_date: null, category: 'main' },
      { publication_id: 'pub-2', access_date: null, category: 'main' },
    ])

    fireEvent.click(screen.getByRole('button', { name: /Открепить источник «Русский язык»/ }))

    expect(save).toHaveBeenCalledWith({
      editions: [{ publication_id: 'pub-1', access_date: null, category: 'main' }],
    })
  })

  it('задаёт дату обращения электронного источника в программе', () => {
    const { save, reportErrors } = renderStep([
      { publication_id: 'pub-3', access_date: null, category: 'additional' },
    ])

    expect(reportErrors).toHaveBeenCalledWith([
      'Выберите хотя бы одно издание из справочника',
      'Укажите дату обращения для источника «Портал»',
    ])

    fireEvent.change(screen.getByLabelText('Дата обращения'), {
      target: { value: '2026-12-08' },
    })

    expect(save).toHaveBeenCalledWith({
      editions: [{ publication_id: 'pub-3', access_date: '2026-12-08', category: 'additional' }],
    })
  })

  it('ошибка валидации, если нет основного источника', () => {
    const { reportErrors } = renderStep([
      { publication_id: 'pub-3', access_date: null, category: 'additional' },
    ])

    expect(reportErrors).toHaveBeenCalledWith([
      'Выберите хотя бы одно издание из справочника',
      'Укажите дату обращения для источника «Портал»',
    ])
  })

  it('добавляет источник в группу через окно со списком и поиском', () => {
    const { save } = renderStep([
      { publication_id: 'pub-2', access_date: null, category: 'main' },
      { publication_id: 'pub-1', access_date: null, category: 'additional' },
    ])

    fireEvent.click(
      group('Дополнительные источники').getByRole('button', { name: 'Добавить источник' }),
    )
    const searchBox = screen.getByLabelText('Поиск по описанию источника')
    const dialog = searchBox.closest('[role="dialog"]') as HTMLElement

    fireEvent.change(searchBox, { target: { value: 'Портал' } })
    expect(
      within(dialog).getByText(
        'Портал. — Колледж, 2026. — Текст : электронный. — URL: https://portal.example.com',
      ),
    ).toBeInTheDocument()

    fireEvent.click(
      within(dialog).getByText(
        'Портал. — Колледж, 2026. — Текст : электронный. — URL: https://portal.example.com',
      ),
    )

    expect(save).toHaveBeenCalledWith({
      editions: [
        { publication_id: 'pub-2', access_date: null, category: 'main' },
        { publication_id: 'pub-1', access_date: null, category: 'additional' },
        { publication_id: 'pub-3', access_date: null, category: 'additional' },
      ],
    })
  })

  it('открепляет прикреплённый источник повторным кликом в окне', () => {
    const { save } = renderStep([{ publication_id: 'pub-2', access_date: null, category: 'main' }])

    fireEvent.click(group('Основные источники').getByRole('button', { name: 'Добавить источник' }))
    const dialog = document.querySelector('[role="dialog"]') as HTMLElement
    const attachedItem = within(dialog)
      .getByText(/Русский язык : учебник/)
      .closest('button')
    expect(attachedItem?.getAttribute('title')).toBe('Открепить источник')

    fireEvent.click(attachedItem as HTMLElement)

    expect(save).toHaveBeenCalledWith({ editions: [] })
  })
})
