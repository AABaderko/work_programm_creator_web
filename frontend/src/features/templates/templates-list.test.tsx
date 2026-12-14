import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { DocumentTemplate } from '@/entities/templates/types'

const { downloadMock, uploadMutateMock } = vi.hoisted(() => ({
  downloadMock: vi.fn(),
  uploadMutateMock: vi.fn(),
}))

vi.mock('@/entities/templates/hooks', () => ({
  useTemplatesQuery: () => ({
    data: { items: templates, total: templates.length },
    isPending: false,
    isError: false,
  }),
  useUploadTemplateFileMutation: () => ({
    mutateAsync: uploadMutateMock,
    isPending: false,
  }),
}))

vi.mock('@/entities/templates/api', () => ({
  templatesApi: { downloadFile: downloadMock },
}))

vi.mock('@/shared/lib/download-file', () => ({ downloadBlob: vi.fn() }))

vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

import { TemplatesList } from '@/features/templates/templates-list'

const baseTemplate: DocumentTemplate = {
  id: 'base-id',
  code: 'work_program_base',
  group: 'work_programs',
  name: 'Базовый шаблон рабочей программы',
  description: 'Базовый шаблон для всех рабочих программ',
  file: {
    id: 'file-1',
    original_name: 'work-plan-template.docx',
    size: 1024,
    uploaded_at: '2026-12-14T00:00:00Z',
  },
  updated_at: '2026-12-14T00:00:00Z',
}

const professionalModuleTemplate: DocumentTemplate = {
  id: 'pm-id',
  code: 'work_program_professional_module',
  group: 'work_programs',
  name: 'Шаблон рабочей программы профессионального модуля',
  description: 'Место для загрузки и использования',
  file: null,
  updated_at: '2026-12-14T00:00:00Z',
}

const templates: DocumentTemplate[] = [baseTemplate, professionalModuleTemplate]

describe('TemplatesList', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    downloadMock.mockReset()
    uploadMutateMock.mockReset()
  })

  it('показывает обе группы шаблонов', () => {
    render(<TemplatesList canManage />)

    expect(screen.getByText('Рабочие программы')).toBeInTheDocument()
    expect(screen.getByText('Календарно-тематические планы')).toBeInTheDocument()
    expect(screen.getByText(/Пока нет шаблонов в этой группе/)).toBeInTheDocument()
  })

  it('скачивает файл шаблона', async () => {
    const content = new Blob(['docx-bytes'])
    downloadMock.mockResolvedValueOnce(content)

    render(<TemplatesList canManage />)
    fireEvent.click(screen.getByRole('button', { name: 'Скачать шаблон «Базовый шаблон рабочей программы»' }))

    await waitFor(() => {
      expect(downloadMock).toHaveBeenCalledWith('base-id')
    })
  })

  it('блокирует скачивание, если у шаблона нет файла', () => {
    render(<TemplatesList canManage />)

    const button = screen.getByRole('button', {
      name: 'Скачать шаблон «Шаблон рабочей программы профессионального модуля»',
    })
    expect(button).toBeDisabled()
    expect(downloadMock).not.toHaveBeenCalled()
  })

  it('загружает свою версию файла шаблона', async () => {
    uploadMutateMock.mockResolvedValueOnce(baseTemplate)

    render(<TemplatesList canManage />)
    const input = screen.getByLabelText('Файл шаблона «Базовый шаблон рабочей программы»')
    const file = new File(['docx'], 'my-template.docx', { type: 'application/octet-stream' })
    fireEvent.change(input, { target: { files: [file] } })

    await waitFor(() => {
      expect(uploadMutateMock).toHaveBeenCalledWith({ templateId: 'base-id', file })
    })
  })

  it('не показывает загрузку без права plans:manage', () => {
    render(<TemplatesList canManage={false} />)

    expect(
      screen.queryByRole('button', { name: /Загрузить свою версию/ }),
    ).not.toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Скачать шаблон «Базовый шаблон рабочей программы»' }),
    ).toBeEnabled()
  })
})
