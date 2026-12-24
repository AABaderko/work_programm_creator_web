import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { describe, expect, it, vi } from 'vitest'

const updateMutation = {
  mutateAsync: vi.fn(),
  mutate: vi.fn(),
  isPending: false,
  error: null,
}
const advanceMutation = {
  mutateAsync: vi.fn(),
  mutate: vi.fn(),
  isPending: false,
  error: null,
}
const generateMutation = {
  mutateAsync: vi.fn(),
  mutate: vi.fn(),
  isPending: false,
  error: null,
}

vi.mock('@/entities/workProgram/hooks', () => ({
  useUpdateWorkProgramMutation: () => updateMutation,
  useAdvanceWorkProgramMutation: () => advanceMutation,
  useGenerateWorkProgramMutation: () => generateMutation,
  useWorkProgramSamplesQuery: () => ({
    data: { items: [], total: 0 },
    isPending: false,
  }),
  useUploadWorkProgramSampleMutation: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
  useApplySampleContentMutation: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
}))

import { WorkProgramEditor } from '@/features/workProgram/work-program-editor'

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
  current_step: 2,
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

describe('WorkProgramEditor', () => {
  it('блокирует этапы, до которых пользователь ещё не дошёл', () => {
    render(
      <MemoryRouter>
        <WorkProgramEditor detail={detail} />
      </MemoryRouter>,
    )

    expect(screen.getByRole('button', { name: /Сверка данных/ })).toBeEnabled()
    expect(screen.getByRole('button', { name: /Примерная программа/ })).toBeEnabled()
    expect(screen.getByRole('button', { name: /Коды компетенций/ })).toBeDisabled()
    expect(screen.getByRole('button', { name: /Объём часов/ })).toBeDisabled()
    expect(screen.getByText('Этап 2. Примерная программа')).toBeInTheDocument()
  })
  it('блокирует переход дальше, пока ИИ обрабатывает загруженный файл', () => {
    render(
      <MemoryRouter>
        <WorkProgramEditor detail={{ ...detail, samples_processing: true }} />
      </MemoryRouter>,
    )
    expect(screen.getByRole('button', { name: /Далее/ })).toBeDisabled()
    expect(screen.getByText(/ИИ обрабатывает загруженный файл/)).toBeInTheDocument()
  })

  it('показывает кнопку формирования на любом этапе и блокирует при ошибках', () => {
    render(
      <MemoryRouter>
        <WorkProgramEditor
          detail={{
            ...detail,
            current_step: 8,
            generation_errors: [{ step: 5, message: 'err' }],
          }}
        />
      </MemoryRouter>,
    )

    const btn = screen.getByRole('button', { name: /Сформировать файлы/ })
    expect(btn).toBeInTheDocument()
    expect(btn).toBeDisabled()
  })

  it('разрешает формирование после прохождения всех этапов без ошибок', () => {
    render(
      <MemoryRouter>
        <WorkProgramEditor detail={{ ...detail, current_step: 8, generation_errors: [] }} />
      </MemoryRouter>,
    )

    expect(screen.getByRole('button', { name: /Сформировать файлы/ })).toBeEnabled()
  })

  it('блокирует формирование, если на этапе 5 есть поля без названия', async () => {
    render(
      <MemoryRouter>
        <WorkProgramEditor
          detail={{
            ...detail,
            current_step: 8,
            generation_errors: [],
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
            sections: [
              {
                id: 'section-1',
                semester: 1,
                title: '',
                position: 0,
                number: 1,
                total_hours: 0,
                practical_hours: 0,
                self_study_hours: 0,
                has_practical_lab: false,
                themes: [],
              },
            ],
          }}
        />
      </MemoryRouter>,
    )

    const generateButton = screen.getByRole('button', { name: /Сформировать файлы/ })
    expect(generateButton).toBeEnabled()

    fireEvent.click(screen.getByRole('button', { name: /Тематический план/ }))
    await waitFor(() => {
      expect(generateButton).toBeDisabled()
    })
  })

  it('показывает ошибки этапа рядом с итогами, включая превышение вида занятий', async () => {
    render(
      <MemoryRouter>
        <WorkProgramEditor
          detail={{
            ...detail,
            current_step: 5,
            hours: {
              ...detail.hours,
              rows: [],
            },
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
            sections: [
              {
                id: 'section-1',
                semester: 1,
                title: 'Раздел',
                position: 0,
                number: 1,
                total_hours: 100,
                practical_hours: 0,
                self_study_hours: 0,
                has_practical_lab: false,
                themes: [
                  {
                    id: 'theme-1',
                    title: 'Тема',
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
          }}
        />
      </MemoryRouter>,
    )

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Исправьте ошибки этапа')
      expect(screen.getByRole('alert')).toHaveTextContent(
        'Семестр 1: превышены часы лекций — указано 100 ч, а в плане 12 ч',
      )
    })
  })
})
