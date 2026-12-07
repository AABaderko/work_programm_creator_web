import { fireEvent, render, screen } from '@testing-library/react'
import { Tabs, type TabItem } from '@/shared/ui/tabs'

const tabs: TabItem[] = [
  { id: 'first', label: 'Первая', content: <div>Содержимое первой</div> },
  { id: 'second', label: 'Вторая', content: <div>Содержимое второй</div> },
]

describe('Tabs', () => {
  it('показывает только активную вкладку', () => {
    render(<Tabs tabs={tabs} />)

    expect(screen.getByRole('tab', { name: 'Первая' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Содержимое первой')
    expect(screen.queryByText('Содержимое второй')).toBeNull()

    fireEvent.click(screen.getByRole('tab', { name: 'Вторая' }))

    expect(screen.getByRole('tab', { name: 'Вторая' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Содержимое второй')
    expect(screen.queryByText('Содержимое первой')).toBeNull()
  })

  it('собирает вкладки одной группы в отдельный ряд', () => {
    const groupedTabs: TabItem[] = [
      { id: 'first', label: 'Первая', group: 'common', content: <div /> },
      { id: 'second', label: 'Вторая', group: 'disciplines', content: <div /> },
      { id: 'third', label: 'Третья', group: 'disciplines', content: <div /> },
      { id: 'fourth', label: 'Четвёртая', group: 'common', content: <div /> },
    ]

    const { container } = render(<Tabs tabs={groupedTabs} />)
    const rows = container.querySelectorAll('[data-group]')

    expect(rows).toHaveLength(2)
    expect(rows[0]?.textContent).toBe('ПерваяЧетвёртая')
    expect(rows[1]?.textContent).toBe('ВтораяТретья')
    expect(screen.getAllByRole('tab').map((tab) => tab.textContent)).toEqual([
      'Первая',
      'Четвёртая',
      'Вторая',
      'Третья',
    ])
  })
})
