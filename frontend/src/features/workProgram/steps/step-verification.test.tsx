import { render, screen } from '@testing-library/react'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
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
    discipline_semesters: [],
    validation_errors: [],
    generation_errors: [],
    samples_processing: false,
    ...overrides,
  }
}

describe('StepVerification', () => {
  it('показывает переключатель, пока этап не пройден', () => {
    render(
      <StepVerification
        detail={detail({ verified: false, current_step: 1 })}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.getByRole('switch', { name: /Данные проверены/ })).toBeInTheDocument()
  })

  it('скрывает переключатель после прохождения этапа, оставляя подпись', () => {
    render(
      <StepVerification
        detail={detail({ verified: true, current_step: 2 })}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.queryByRole('switch')).not.toBeInTheDocument()
    expect(
      screen.getByText('Данные проверены — можно переходить к следующему этапу'),
    ).toBeInTheDocument()
  })

  it('разделяет ответственных лиц и документы', () => {
    render(
      <StepVerification
        detail={detail({
          responsible: [
            { label: 'Разработчик', full_name: 'Иванов Иван' },
            { label: 'Председатель ЦМК', full_name: 'Петров Пётр' },
            { label: 'Протокол ЦМК', full_name: '№ 5 от 01.09.2026' },
            { label: 'Приказ ФГОС', full_name: '№ 123 от 02.09.2026' },
          ],
        })}
        save={vi.fn()}
        reportErrors={vi.fn()}
      />,
    )

    expect(screen.getByRole('heading', { name: 'Ответственные лица' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Документы' })).toBeInTheDocument()
    expect(screen.getByText('Приказ ФГОС')).toBeInTheDocument()
    expect(screen.queryByText('Приказ ФОС')).not.toBeInTheDocument()
  })
})
