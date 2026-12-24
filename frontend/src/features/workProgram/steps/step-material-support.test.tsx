import { fireEvent, render, screen } from '@testing-library/react'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { StepMaterialSupport } from '@/features/workProgram/steps/step-material-support'
import { describe, expect, it, vi } from 'vitest'

vi.mock('@/entities/auditorium/hooks', () => ({
  useAuditoriumGroupsQuery: () => ({
    data: {
      items: [
        { id: 'group-1', plan_id: 'plan-1', name: 'Кабинеты', position: 0 },
        { id: 'group-2', plan_id: 'plan-1', name: 'Залы', position: 1 },
      ],
    },
    isPending: false,
  }),
  useAuditoriumsQuery: () => ({
    data: {
      items: [
        {
          id: 'aud-1',
          plan_id: 'plan-1',
          group_id: 'group-1',
          num_order: 1,
          name: 'Кабинет 101',
          position: 0,
        },
        {
          id: 'aud-2',
          plan_id: 'plan-1',
          group_id: 'group-1',
          num_order: 2,
          name: 'Кабинет 102',
          position: 1,
        },
        {
          id: 'aud-3',
          plan_id: 'plan-1',
          group_id: 'group-2',
          num_order: 3,
          name: 'Спортивный зал',
          position: 2,
        },
      ],
    },
    isPending: false,
  }),
}))

function detail(auditoriumIds: string[] = []): WorkProgramDetail {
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
    current_step: 6,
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
    auditorium_ids: auditoriumIds,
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

describe('StepMaterialSupport', () => {
  it('показывает аудитории по группам и отмечает выбранные', () => {
    render(<StepMaterialSupport detail={detail(['aud-2'])} save={vi.fn()} reportErrors={vi.fn()} />)

    expect(screen.getByText('Кабинеты')).toBeInTheDocument()
    expect(screen.getByText('Залы')).toBeInTheDocument()
    expect(screen.getByLabelText('Кабинет 101')).not.toBeChecked()
    expect(screen.getByLabelText('Кабинет 102')).toBeChecked()
    expect(screen.getByLabelText('Спортивный зал')).not.toBeChecked()
  })

  it('сохраняет выбранные аудитории', () => {
    const save = vi.fn()
    render(<StepMaterialSupport detail={detail(['aud-1'])} save={save} reportErrors={vi.fn()} />)

    fireEvent.click(screen.getByLabelText('Спортивный зал'))

    expect(save).toHaveBeenCalledWith({ auditorium_ids: ['aud-1', 'aud-3'] })
  })

  it('сообщает об ошибке, если аудитории не выбраны', () => {
    const reportErrors = vi.fn()
    render(<StepMaterialSupport detail={detail()} save={vi.fn()} reportErrors={reportErrors} />)

    expect(reportErrors).toHaveBeenCalledWith(['Выберите хотя бы одну аудиторию из учебного плана'])
  })
})
