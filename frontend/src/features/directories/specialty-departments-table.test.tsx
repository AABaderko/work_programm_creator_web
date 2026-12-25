import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { Department } from '@/entities/department/types'
import type { SpecialtyDepartment } from '@/entities/specialtyDepartment/types'

const { mutateMock } = vi.hoisted(() => ({ mutateMock: vi.fn() }))

vi.mock('@/entities/specialtyDepartment/hooks', () => ({
  useAssignSpecialtyDepartmentMutation: () => ({ mutateAsync: mutateMock }),
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}))

import { SpecialtyDepartmentsTable } from '@/features/directories/specialty-departments-table'

const specialties: SpecialtyDepartment[] = [
  {
    id: 'spec-1',
    spec_code: '09.02.06',
    spec_name: 'Сетевое и системное администрирование',
    department_id: null,
  },
  {
    id: 'spec-2',
    spec_code: '44.02.02',
    spec_name: 'Преподавание в начальных классах',
    department_id: 'dep-1',
  },
]

const departments: Department[] = [
  {
    id: 'dep-1',
    code: 'АИТ',
    name: 'Отделение информационных технологий',
    head: null,
    is_system: true,
  },
  { id: 'dep-2', code: 'ТПОП', name: 'Отделение педагогики', head: null, is_system: true },
]

describe('SpecialtyDepartmentsTable', () => {
  it('показывает уникальные коды и текущее отделение', () => {
    render(
      <SpecialtyDepartmentsTable specialties={specialties} departments={departments} canManage />,
    )
    expect(screen.getByText('09.02.06')).toBeInTheDocument()
    expect(screen.getByText('44.02.02')).toBeInTheDocument()
    expect(screen.getByText('Сетевое и системное администрирование')).toBeInTheDocument()
    expect(screen.getByText('Преподавание в начальных классах')).toBeInTheDocument()
    expect(screen.getByLabelText('Отделение для 44.02.02')).toHaveValue('АИТ')
    expect(screen.getByLabelText('Отделение для 09.02.06')).toHaveValue('Не задано')
  })

  it('отправляет выбранное отделение в API', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce(specialties[0])
    render(
      <SpecialtyDepartmentsTable specialties={specialties} departments={departments} canManage />,
    )
    fireEvent.keyDown(screen.getByLabelText('Отделение для 09.02.06'), { key: 'ArrowDown' })
    const option = await screen.findByRole('option', { name: /ТПОП/ })
    fireEvent.click(option)
    await waitFor(() => expect(mutateMock).toHaveBeenCalledTimes(1))
    expect(mutateMock).toHaveBeenCalledWith({
      id: 'spec-1',
      payload: { department_id: 'dep-2' },
    })
  })

  it('не даёт менять отделение без прав', () => {
    render(
      <SpecialtyDepartmentsTable
        specialties={specialties}
        departments={departments}
        canManage={false}
      />,
    )
    expect(screen.getByLabelText('Отделение для 09.02.06')).toBeDisabled()
  })
})
