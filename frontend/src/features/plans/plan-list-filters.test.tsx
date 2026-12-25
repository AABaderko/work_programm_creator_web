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
  it('в закрытом поле показывает «Все», после открытия — года из базы', () => {
    renderFilters()
    const combobox = screen.getByRole('combobox', { name: 'Фильтр по году начала' })
    expect(combobox).toHaveValue('Все')
    fireEvent.click(combobox)
    expect(screen.getByRole('option', { name: '2027' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '2026' })).toBeInTheDocument()
    expect(screen.queryByPlaceholderText('Фильтр по группе')).toBeNull()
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
    const combobox = screen.getByRole('combobox', { name: 'Фильтр по году начала' })
    fireEvent.click(combobox)
    fireEvent.click(screen.getByRole('option', { name: '2027' }))
    expect(onYearChange).toHaveBeenCalledWith('2027')
    fireEvent.click(combobox)
    fireEvent.click(screen.getByRole('option', { name: 'Все' }))
    expect(onYearChange).toHaveBeenCalledWith('')
  })
})
