import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { Auditorium, AuditoriumGroup } from '@/entities/auditorium/types'
const mocks = vi.hoisted(() => ({
  groups: { data: { items: [] as AuditoriumGroup[], total: 0 }, isPending: false },
  auditoriums: { data: { items: [] as Auditorium[], total: 0 }, isPending: false },
  createGroup: vi.fn(),
  updateGroup: vi.fn(),
  deleteGroup: vi.fn(),
  createAuditorium: vi.fn(),
  updateAuditorium: vi.fn(),
  deleteAuditorium: vi.fn(),
}))
vi.mock('@/entities/auditorium/hooks', () => ({
  useAuditoriumGroupsQuery: () => mocks.groups,
  useAuditoriumsQuery: () => mocks.auditoriums,
  useCreateAuditoriumGroupMutation: () => ({ mutateAsync: mocks.createGroup, isPending: false }),
  useUpdateAuditoriumGroupMutation: () => ({ mutateAsync: mocks.updateGroup, isPending: false }),
  useDeleteAuditoriumGroupMutation: () => ({ mutateAsync: mocks.deleteGroup, isPending: false }),
  useCreateAuditoriumMutation: () => ({ mutateAsync: mocks.createAuditorium, isPending: false }),
  useUpdateAuditoriumMutation: () => ({ mutateAsync: mocks.updateAuditorium, isPending: false }),
  useDeleteAuditoriumMutation: () => ({ mutateAsync: mocks.deleteAuditorium, isPending: false }),
}))
import { AuditoriumsSection } from '@/features/plans/auditoriums-section'
const groups: AuditoriumGroup[] = [
  { id: 'g1', plan_id: 'p1', name: 'КАБИНЕТЫ', position: 0 },
  { id: 'g2', plan_id: 'p1', name: 'ЗАЛЫ', position: 1 },
]
const auditoriums: Auditorium[] = [
  {
    id: 'a1',
    plan_id: 'p1',
    group_id: 'g1',
    num_order: 2,
    name: 'Социально-гуманитарных дисциплин',
    position: 1,
  },
  { id: 'a2', plan_id: 'p1', group_id: 'g2', num_order: 5, name: 'Спортивный зал', position: 4 },
]
describe('AuditoriumsSection', () => {
  it('показывает группы плана и относящиеся к ним аудитории', () => {
    mocks.groups = {
      data: { items: groups, total: groups.length },
      isPending: false,
    }
    mocks.auditoriums = {
      data: { items: auditoriums, total: auditoriums.length },
      isPending: false,
    }
    render(<AuditoriumsSection planId="p1" canManage={false} />)
    expect(screen.getByText('КАБИНЕТЫ')).toBeInTheDocument()
    expect(screen.getByText('ЗАЛЫ')).toBeInTheDocument()
    expect(screen.getByText('Социально-гуманитарных дисциплин')).toBeInTheDocument()
    expect(screen.getByText('Спортивный зал')).toBeInTheDocument()
    // Колонка «№» не отображается.
    expect(screen.queryByText('№')).toBeNull()
    // Без прав управления действий и кнопок нет.
    expect(screen.queryByText('Добавить группу')).toBeNull()
    expect(screen.queryByText('Действия')).toBeNull()
  })
  it('показывает заглушку, когда записей нет', () => {
    mocks.groups = { data: { items: [], total: 0 }, isPending: false }
    mocks.auditoriums = { data: { items: [], total: 0 }, isPending: false }
    render(<AuditoriumsSection planId="p1" canManage={false} />)
    expect(screen.getByText('Записей пока нет')).toBeInTheDocument()
  })
})
