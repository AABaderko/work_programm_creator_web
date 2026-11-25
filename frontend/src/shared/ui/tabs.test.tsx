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
})
