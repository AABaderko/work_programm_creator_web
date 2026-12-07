import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { AxiosError, type AxiosResponse } from 'axios'
import { describe, expect, it, vi } from 'vitest'
import { PLAN_UPDATE_CONFIRMATION_REQUIRED } from '@/entities/educationalPlan/lib/plan-update-confirmation'
import type {
  EducationalPlan,
  ImportEducationalPlanRequest,
} from '@/entities/educationalPlan/types'

const { mutateMock } = vi.hoisted(() => ({ mutateMock: vi.fn() }))

vi.mock('@/entities/educationalPlan/hooks', () => ({
  useImportEducationalPlanMutation: () => ({ mutateAsync: mutateMock }),
}))

import { PlanUploadForm } from '@/features/plans/plan-upload-form'

function apiError(message: string): AxiosError {
  const response = {
    status: 400,
    statusText: 'Bad Request',
    headers: {},
    config: {},
    data: { detail: message },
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
  program_kind: 'специальность',
  ed_form: 'очная',
  year_begin: 2024,
  fgos_number: null,
  fgos_date: null,
  ratif_number: null,
  ratif_date: null,
  uploaded_at: '2024-09-01T10:00:00Z',
  changed_at: null,
} as EducationalPlan

function planFile(name: string): File {
  return new File(['<Document />'], name, {
    type: 'application/xml',
    lastModified: 1_700_000_000_000,
  })
}

function fileInput(): HTMLInputElement {
  return screen.getByLabelText('Файлы учебных планов')
}

describe('PlanUploadForm', () => {
  it('показывает выбранные файлы списком и подставляет группу из имени', () => {
    render(<PlanUploadForm />)

    fireEvent.change(fileInput(), {
      target: {
        files: [planFile('000группа 956_название.osf'), planFile('план.osf')],
      },
    })

    expect(screen.getByText('000группа 956_название.osf')).toBeInTheDocument()
    expect(screen.getByText('план.osf')).toBeInTheDocument()
    const groupLabels = screen.getAllByText('Группа')
    expect(groupLabels).toHaveLength(2)
    expect(groupLabels[0]).toBeVisible()
    expect(groupLabels[0]).not.toHaveClass('sr-only')
    const groupFields = screen.getAllByPlaceholderText('Например, 956') as HTMLInputElement[]
    expect(groupLabels[0]?.nextElementSibling).toBe(groupFields[0])
    expect(groupFields[0]?.value).toBe('956')
    expect(groupFields[1]?.value).toBe('')
    expect(screen.getAllByText('Ожидает загрузки')).toHaveLength(2)
    expect(screen.queryByText('Перетащите файлы .osf или .onf сюда')).toBeNull()
    const dropZone = screen.getByRole('group', { name: 'Область загрузки файлов' })
    expect(within(dropZone).getByRole('list', { name: 'Список файлов' })).toBeInTheDocument()
    expect(within(dropZone).queryByRole('button', { name: 'Выбрать файлы' })).toBeNull()
  })

  it('открывает выбор файлов отдельной кнопкой и добавляет файлы перетаскиванием', () => {
    const clickSpy = vi.spyOn(HTMLInputElement.prototype, 'click').mockImplementation(() => {})
    render(<PlanUploadForm />)

    fireEvent.click(screen.getByRole('button', { name: 'Выбрать файлы' }))
    expect(clickSpy).toHaveBeenCalledTimes(1)
    clickSpy.mockRestore()

    const dropZone = screen.getByRole('group', { name: 'Область загрузки файлов' })
    fireEvent.drop(dropZone, { dataTransfer: { files: [planFile('план.osf')] } })
    expect(screen.getByText('план.osf')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Убрать план.osf' }))
    expect(screen.queryByText('план.osf')).toBeNull()
  })

  it('загружает файлы, показывает ошибки, завершает и очищает список', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce(uploadedPlan)
    mutateMock.mockRejectedValueOnce(apiError('Неверный XML'))

    render(<PlanUploadForm />)

    fireEvent.change(fileInput(), {
      target: {
        files: [planFile('000группа 956_название.osf'), planFile('план.osf')],
      },
    })
    fireEvent.change(screen.getAllByPlaceholderText('Например, 956')[1] as HTMLInputElement, {
      target: { value: 'Т-101' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Загрузить' }))

    await waitFor(() => expect(mutateMock).toHaveBeenCalledTimes(2))
    expect(screen.getByText('Загружен')).toBeInTheDocument()
    expect(screen.getByText(/Ошибка: Неверный XML/)).toBeInTheDocument()

    const calls = mutateMock.mock.calls.map((call) => call[0] as ImportEducationalPlanRequest)
    expect(calls[0]?.group).toBe('956')
    expect(calls[1]?.group).toBe('Т-101')
    expect(calls[0]).not.toHaveProperty('file_changed_at')

    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Завершить' })).toBeInTheDocument(),
    )
    fireEvent.click(screen.getByRole('button', { name: 'Завершить' }))

    await waitFor(() => expect(screen.queryByText('000группа 956_название.osf')).toBeNull())
    expect(screen.queryByText('план.osf')).toBeNull()
    expect(screen.getByRole('button', { name: 'Загрузить' })).toBeDisabled()
  })

  it('спрашивает подтверждение при повторной загрузке и обновляет план', async () => {
    mutateMock.mockReset()
    mutateMock.mockRejectedValueOnce(apiError(PLAN_UPDATE_CONFIRMATION_REQUIRED))
    mutateMock.mockResolvedValueOnce(uploadedPlan)

    render(<PlanUploadForm />)
    fireEvent.change(fileInput(), {
      target: { files: [planFile('000группа 956_название.osf')] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Загрузить' }))

    expect(await screen.findByText('Обновить учебный план?')).toBeInTheDocument()
    expect(screen.getByText(/уже загружен/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Обновить' }))

    await waitFor(() => expect(mutateMock).toHaveBeenCalledTimes(2))
    const secondCall = mutateMock.mock.calls[1]?.[0] as ImportEducationalPlanRequest
    expect(secondCall.confirm_update).toBe(true)
    expect(await screen.findByText('Загружен')).toBeInTheDocument()
  })

  it('отменяет обновление существующего плана', async () => {
    mutateMock.mockReset()
    mutateMock.mockRejectedValueOnce(apiError(PLAN_UPDATE_CONFIRMATION_REQUIRED))

    render(<PlanUploadForm />)
    fireEvent.change(fileInput(), {
      target: { files: [planFile('000группа 956_название.osf')] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Загрузить' }))

    expect(await screen.findByText('Обновить учебный план?')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Отмена' }))

    expect(await screen.findByText('Ошибка: Обновление отменено')).toBeInTheDocument()
    expect(mutateMock).toHaveBeenCalledTimes(1)
  })
})
