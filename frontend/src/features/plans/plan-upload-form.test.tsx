import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { AxiosError, type AxiosResponse } from 'axios'
import { describe, expect, it, vi } from 'vitest'
import type {
  EducationalPlan,
  ImportEducationalPlanRequest,
} from '@/entities/educationalPlan/types'

const { mutateMock } = vi.hoisted(() => ({ mutateMock: vi.fn() }))

vi.mock('@/entities/educationalPlan/hooks', () => ({
  useImportEducationalPlanMutation: () => ({ mutateAsync: mutateMock, isPending: false }),
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}))

import { PlanUploadForm } from '@/features/plans/plan-upload-form'

function groupError(): AxiosError {
  const response = {
    status: 400,
    statusText: 'Bad Request',
    headers: {},
    config: {},
    data: {
      detail: 'В названии файла не указана группа. Заполните поле «Группа» и повторите загрузку',
    },
  } as unknown as AxiosResponse<{ detail: string }>
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', undefined, undefined, response)
}

const uploadedPlan = {
  id: 'plan-1',
  file_name: 'plan.osf',
  group_name: 'Т-101',
  spec_code: '09.02.07',
  spec_name: 'Информационные системы',
  fgos_version: '4',
  document_type: 'спо',
  ed_form: 'очная',
  year_begin: 2024,
  fgos_number: null,
  fgos_date: null,
  ratif_number: null,
  ratif_date: null,
  uploaded_at: '2024-09-01T10:00:00Z',
  changed_at: null,
} as EducationalPlan

describe('PlanUploadForm', () => {
  it('highlights the group field after a group error and retries with file_changed_at', async () => {
    mutateMock.mockReset()
    mutateMock.mockRejectedValueOnce(groupError())
    mutateMock.mockResolvedValueOnce(uploadedPlan)

    render(<PlanUploadForm />)

    const file = new File(['<Document />'], 'plan.osf', {
      type: 'application/xml',
      lastModified: 1_700_000_000_000,
    })
    fireEvent.change(screen.getByLabelText(/Файл учебного плана/i), {
      target: { files: [file] },
    })
    fireEvent.click(screen.getByRole('button', { name: /Загрузить план/i }))

    const groupInput = await screen.findByLabelText(/Группа/i)
    await waitFor(() => expect(groupInput).toHaveAttribute('aria-invalid', 'true'))
    expect(screen.getByText(/Укажите группу и повторите загрузку/i)).toBeInTheDocument()

    fireEvent.change(groupInput, { target: { value: 'Т-101' } })
    fireEvent.click(screen.getByRole('button', { name: /Загрузить план/i }))

    await waitFor(() => expect(mutateMock).toHaveBeenCalledTimes(2))
    const secondCall = mutateMock.mock.calls[1]?.[0] as ImportEducationalPlanRequest
    expect(secondCall.file).toBe(file)
    expect(secondCall.group).toBe('Т-101')
    expect(secondCall.file_changed_at).toBe(new Date(file.lastModified).toISOString())
  })
})
