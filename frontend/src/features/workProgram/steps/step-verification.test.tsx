import { fireEvent, render, screen } from '@testing-library/react'
import type { ResponsiblePerson, WorkProgramDetail } from '@/entities/workProgram/types'
import { StepVerification } from '@/features/workProgram/steps/step-verification'
import { describe, expect, it, vi } from 'vitest'

function detail(overrides: Partial<WorkProgramDetail>): WorkProgramDetail {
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
    current_step: 1,
    is_completed: false,
    verified: false,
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
    ...overrides,
  }
}

const responsible: ResponsiblePerson[] = [
  {
    label: 'Составитель',
    full_name: 'Иванов Иван',
    linked_full_name: 'Иванов Иван',
    editable: false,
  },
  {
    label: 'Председатель ЦМК',
    full_name: 'Петров Пётр',
    linked_full_name: 'Петров Пётр',
    editable: true,
  },
  {
    label: 'Протокол',
    full_name: '№ 5 от 01.09.2026',
    linked_full_name: '№ 5 от 01.09.2026',
    editable: false,
  },
  {
    label: 'Приказ ФГОС',
    full_name: '№ 123 от 02.09.2026',
    linked_full_name: '№ 123 от 02.09.2026',
    editable: false,
  },
]

function expectedPayload(fullName: string) {
  return responsible.map((person) => ({
    label: person.label,
    full_name: person.label === 'Председатель ЦМК' ? fullName : person.full_name,
  }))
}

describe('StepVerification', () => {
  it('больше не требует подтверждения проверки данных', () => {
    const reportErrors = vi.fn()
    render(
      <StepVerification
        detail={detail({ responsible })}
        save={vi.fn()}
        reportErrors={reportErrors}
      />,
    )

    expect(screen.queryByRole('switch')).not.toBeInTheDocument()
    expect(reportErrors).toHaveBeenCalledWith([])
  })

  it('позволяет вручную изменить ответственное лицо и сохраняет текст', () => {
    const save = vi.fn()
    render(<StepVerification detail={detail({ responsible })} save={save} reportErrors={vi.fn()} />)

    fireEvent.change(screen.getByLabelText('Председатель ЦМК'), {
      target: { value: 'Сидоров Сидор' },
    })

    expect(save).toHaveBeenCalledWith({ responsible: expectedPayload('Сидоров Сидор') })
  })

  it('показывает кнопку без текста и возвращает значение связанного источника', () => {
    const save = vi.fn()
    render(<StepVerification detail={detail({ responsible })} save={save} reportErrors={vi.fn()} />)

    expect(
      screen.queryByRole('button', { name: 'Обновить: Председатель ЦМК' }),
    ).not.toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Председатель ЦМК'), {
      target: { value: 'Сидоров Сидор' },
    })

    const refresh = screen.getByRole('button', { name: 'Обновить: Председатель ЦМК' })
    expect(refresh.textContent).toBe('')
    // Иконка обновления расположена слева от поля.
    expect(refresh.parentElement?.firstElementChild).toBe(refresh)

    fireEvent.click(refresh)

    expect(screen.getByLabelText('Председатель ЦМК')).toHaveValue('Петров Пётр')
    expect(save).toHaveBeenLastCalledWith({ responsible: expectedPayload('Петров Пётр') })
  })

  it('показывает группу из учебного плана без редактирования, слева и жирным', () => {
    render(
      <StepVerification detail={detail({ responsible })} save={vi.fn()} reportErrors={vi.fn()} />,
    )

    const group = screen.getByLabelText('Группа')
    expect(group).toHaveAttribute('readonly')
    // Неизменяемое поле нельзя сфокусировать кликом.
    expect(group).toHaveAttribute('tabindex', '-1')
    expect(group).toHaveValue('956')
    expect(group).not.toHaveClass('text-right')
    expect(group).toHaveClass('font-bold')
  })

  it('выравнивает значения ответственных по правому краю и выделяет жирным', () => {
    render(
      <StepVerification detail={detail({ responsible })} save={vi.fn()} reportErrors={vi.fn()} />,
    )

    const chair = screen.getByLabelText('Председатель ЦМК')
    expect(chair).toHaveClass('text-right')
    expect(chair).toHaveClass('font-bold')
  })

  it('не даёт редактировать протокол и приказ ФГОС', () => {
    render(
      <StepVerification detail={detail({ responsible })} save={vi.fn()} reportErrors={vi.fn()} />,
    )

    const protocol = screen.getByLabelText('Протокол')
    expect(protocol).toHaveAttribute('readonly')
    expect(protocol).toHaveAttribute('tabindex', '-1')
    expect(protocol).toHaveValue('№ 5 от 01.09.2026')
    const order = screen.getByLabelText('Приказ ФГОС')
    expect(order).toHaveAttribute('readonly')
    expect(order).toHaveAttribute('tabindex', '-1')
    expect(order).toHaveValue('№ 123 от 02.09.2026')
    expect(screen.queryByRole('button', { name: 'Обновить: Протокол' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Обновить: Приказ ФГОС' })).not.toBeInTheDocument()
  })

  it('показывает составителя в таком же поле, но без редактирования', () => {
    render(
      <StepVerification detail={detail({ responsible })} save={vi.fn()} reportErrors={vi.fn()} />,
    )

    const creator = screen.getByLabelText('Составитель')
    expect(creator).toHaveAttribute('readonly')
    expect(creator).toHaveValue('Иванов Иван')
    expect(creator).toHaveClass('text-right')
    expect(creator).toHaveClass('font-bold')
    expect(screen.queryByRole('button', { name: 'Обновить: Составитель' })).not.toBeInTheDocument()
  })

  it('разделяет ответственных лиц и документы', () => {
    render(
      <StepVerification detail={detail({ responsible })} save={vi.fn()} reportErrors={vi.fn()} />,
    )

    expect(screen.getByRole('heading', { name: 'Ответственные лица' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Документы' })).toBeInTheDocument()
    expect(screen.getByText('Приказ ФГОС')).toBeInTheDocument()
    expect(screen.queryByText('Приказ ФОС')).not.toBeInTheDocument()
  })
})
