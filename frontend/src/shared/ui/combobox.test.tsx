import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { Combobox, type ComboboxOption } from '@/shared/ui/combobox'

const options: ComboboxOption[] = [
  { value: 'u1', label: 'Бадерко А.А.', hint: 'baderko' },
  { value: 'u2', label: 'Васильев П.П.', hint: 'vasiliev' },
  { value: 'u3', label: 'Гаврилов С.С.', hint: 'gavrilov' },
  { value: 'u4', label: 'Дмитриев К.К.', hint: 'dmitriev' },
  { value: 'u5', label: 'Егоров М.М.', hint: 'egorov' },
  { value: 'u6', label: 'Жуков О.О.', hint: 'zhukov' },
  { value: 'u7', label: 'Зотов И.И.', hint: 'zotov' },
]

function setup(props: Partial<Parameters<typeof Combobox>[0]> = {}): void {
  render(
    <Combobox
      value={props.value ?? null}
      onChangeValue={props.onChangeValue ?? vi.fn()}
      options={props.options ?? options}
      noneLabel={props.noneLabel ?? 'Без заведующего'}
      placeholder={props.placeholder ?? 'Выберите'}
    />,
  )
}

describe('Combobox', () => {
  it('показывает весь список при фокусе и ограничивает его высоту 5 пунктами', () => {
    setup()
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    const list = screen.getByRole('listbox')
    expect(list.children.length).toBe(8) // 7 пользователей + «Без заведующего»
    expect(list.style.maxHeight).toBe(`${5 * 36}px`)
  })

  it('фильтрует список по мере ввода', () => {
    setup()
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    fireEvent.change(input, { target: { value: 'бад' } })
    const items = screen.getAllByRole('option')
    expect(items.length).toBe(1)
    expect(items[0]).toHaveTextContent('Бадерко А.А.')
  })

  it('ищет и по логину', () => {
    setup()
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    fireEvent.change(input, { target: { value: 'zotov' } })
    const items = screen.getAllByRole('option')
    expect(items.length).toBe(1)
    expect(items[0]).toHaveTextContent('Зотов И.И.')
  })

  it('выбирает пункт кликом и закрывает список', () => {
    const onChangeValue = vi.fn()
    setup({ onChangeValue })
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    fireEvent.click(screen.getByText('Гаврилов С.С.'))
    expect(onChangeValue).toHaveBeenCalledWith('u3')
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it('принимает автодополнение по Tab', () => {
    const onChangeValue = vi.fn()
    setup({ onChangeValue })
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    fireEvent.change(input, { target: { value: 'Бад' } })
    fireEvent.keyDown(input, { key: 'Tab' })
    expect(input).toHaveValue('Бадерко А.А.')
    fireEvent.blur(input)
    expect(onChangeValue).toHaveBeenCalledWith('u1')
  })

  it('выбирает «Без заведующего» и передаёт пустую строку', () => {
    const onChangeValue = vi.fn()
    setup({ onChangeValue })
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    fireEvent.click(screen.getByText('Без заведующего'))
    expect(onChangeValue).toHaveBeenCalledWith('')
  })

  it('при blur без совпадений возвращает прежнее значение', () => {
    setup({ value: 'u1' })
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    fireEvent.change(input, { target: { value: 'несуществующее' } })
    fireEvent.blur(input)
    expect(input).toHaveValue('Бадерко А.А.')
  })

  it('при открытии показывает весь список и подсвечивает выбранное цветом темы', () => {
    setup({ value: 'u2' })
    const input = screen.getByRole('combobox')
    fireEvent.focus(input)
    const items = screen.getAllByRole('option')
    expect(items.length).toBe(8) // весь список, не только выбранное
    const selected = items.find((item) => item.textContent?.includes('Васильев'))
    expect(selected).not.toBeNull()
    expect(selected?.className).toContain('bg-primary/10')
    expect(selected).toHaveAttribute('aria-selected', 'true')
  })

  it('подсвечивает пункт под курсором', () => {
    setup()
    fireEvent.focus(screen.getByRole('combobox'))
    const items = screen.getAllByRole('option')
    const target = items.find((item) => item.textContent?.includes('Гаврилов'))
    expect(target).not.toBeNull()
    fireEvent.mouseEnter(target as HTMLElement)
    expect(target?.className).toContain('bg-accent')
  })
})
