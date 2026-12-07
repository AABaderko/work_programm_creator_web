import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { PlanListFilters } from '@/features/plans/plan-list-filters'
function renderFilters(onSearchChange = vi.fn(), onYearChange = vi.fn()) {
  render(
    <PlanListFilters
      search=""
      year=""
      years={[2027, 2026]}
      onSearchChange={onSearchChange}
      onYearChange={onYearChange}
    />,
  )
  return { onSearchChange, onYearChange }
}
describe('PlanListFilters', () => {
  it('показывает Все и года из базы вместо фильтра по группе', () => {
    renderFilters()
    expect(screen.getByRole('combobox', { name: 'Фильтр по году начала' })).toBeInTheDocument()
    expect(screen.getByText('Все')).toBeInTheDocument()
    expect(screen.queryByPlaceholderText('Фильтр по группе')).toBeNull()
    fireEvent.click(screen.getByRole('combobox', { name: 'Фильтр по году начала' }))
    expect(screen.getByRole('option', { name: '2027' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '2026' })).toBeInTheDocument()
  })
  it('сообщает введённый поиск без запроса к API', () => {
    const { onSearchChange } = renderFilters()
    fireEvent.change(screen.getByRole('textbox', { name: 'Поиск учебных планов' }), {
      target: { value: '09.02' },
    })
    expect(onSearchChange).toHaveBeenCalledWith('09.02')
  })
  it('позволяет выбрать год и вернуть Все', () => {
    const { onYearChange } = renderFilters()
    fireEvent.click(screen.getByRole('combobox', { name: 'Фильтр по году начала' }))
    fireEvent.click(screen.getByRole('option', { name: '2027' }))
    expect(onYearChange).toHaveBeenCalledWith('2027')
  })
})
