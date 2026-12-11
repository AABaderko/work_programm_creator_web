import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import type { User } from '@/entities/user/types'
import type { SampleProgram } from '@/entities/workProgram/types'
import { SampleProgramsList } from '@/features/samplePrograms/sample-programs-list'

const { useAllSamplesQueryMock, useMeQueryMock, useDeleteSampleMutationMock } = vi.hoisted(() => ({
  useAllSamplesQueryMock: vi.fn(),
  useMeQueryMock: vi.fn(),
  useDeleteSampleMutationMock: vi.fn(),
}))

vi.mock('@/entities/workProgram/hooks', () => ({
  useAllSamplesQuery: useAllSamplesQueryMock,
  useDeleteSampleMutation: useDeleteSampleMutationMock,
  useSampleContentQuery: () => ({ data: null, isPending: false, isError: false }),
}))

vi.mock('@/entities/session/hooks', () => ({
  useMeQuery: useMeQueryMock,
}))

const role = { code: 'user' } as User['role']
const plainUser = { id: 'user-1', is_superuser: false, role } as unknown as User
const managerUser = {
  id: 'user-2',
  is_superuser: false,
  role: { code: 'manager' } as User['role'],
} as unknown as User

function sample(overrides: Partial<SampleProgram>): SampleProgram {
  return {
    id: 'sample-1',
    discipline_code: 'ОП.01',
    discipline_name: 'Основы',
    status: 'ready',
    ai_error: null,
    spec_code: '09.02.06',
    file_name: 'file.docx',
    preview_file_name: 'file.pdf',
    has_preview_pdf: false,
    created_by_id: 'user-1',
    created_by_name: 'Автор Автор',
    created_at: '2026-12-01T10:00:00Z',
    contents: [],
    ...overrides,
  }
}

function renderList(): void {
  render(
    <MemoryRouter>
      <SampleProgramsList />
    </MemoryRouter>,
  )
}

describe('SampleProgramsList', () => {
  it('обычному пользователю доступно удаление только своих примерных программ', () => {
    useMeQueryMock.mockReturnValue({ data: plainUser })
    useAllSamplesQueryMock.mockReturnValue({
      data: {
        items: [sample({ id: 'own' }), sample({ id: 'foreign', created_by_id: 'user-9' })],
        total: 2,
      },
    })
    useDeleteSampleMutationMock.mockReturnValue({ isPending: false, mutateAsync: vi.fn() })

    renderList()

    expect(screen.getAllByRole('button', { name: 'Удалить' })).toHaveLength(1)
  })

  it('менеджер может удалять любые примерные программы', () => {
    useMeQueryMock.mockReturnValue({ data: managerUser })
    useAllSamplesQueryMock.mockReturnValue({
      data: {
        items: [sample({ id: 'own' }), sample({ id: 'foreign', created_by_id: 'user-9' })],
        total: 2,
      },
    })
    useDeleteSampleMutationMock.mockReturnValue({ isPending: false, mutateAsync: vi.fn() })

    renderList()

    expect(screen.getAllByRole('button', { name: 'Удалить' }).length).toBe(2)
  })
})
