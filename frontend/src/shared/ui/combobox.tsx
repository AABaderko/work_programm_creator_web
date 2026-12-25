import * as React from 'react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { cn } from '@/shared/lib/utils'
import { Input } from '@/shared/ui/input'

export interface ComboboxOption {
  /** Значение поля (идентификатор пользователя). */
  value: string
  /** Основной текст пункта (ФИО). */
  label: string
  /** Дополнительный текст для поиска и отображения (логин). */
  hint?: string
}

interface ComboboxProps {
  id?: string
  /** Accessible-имя поля, когда label визуально не привязан (фильтры, ячейки таблиц). */
  ariaLabel?: string
  /** Текущее значение; null — не выбрано. */
  value: string | null
  onChangeValue: (value: string | '') => void
  options: ComboboxOption[]
  /** Пункт «не назначен» (пустая строка). Отображается первым. */
  noneLabel?: string
  placeholder?: string
  disabled?: boolean
}

/** Максимум видимых без прокрутки пунктов списка. */
const MAX_VISIBLE_OPTIONS = 5
/** Высота пункта списка (h-9 = 36px). */
const OPTION_HEIGHT_PX = 36

function matchesFilter(option: ComboboxOption, filter: string): boolean {
  if (filter === '') {
    return true
  }
  const haystack = `${option.label} ${option.hint ?? ''}`.toLowerCase()
  return haystack.includes(filter)
}

/**
 * Поле с выпадающим списком: ввод фильтрует список, совпадение
 * предлагается как автодополнение (принимается Tab или кликом).
 * Видно максимум 5 пунктов, остальное — прокруткой.
 */
export function Combobox({
  id,
  ariaLabel,
  value,
  onChangeValue,
  options,
  noneLabel,
  placeholder,
  disabled = false,
}: ComboboxProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const [inputValue, setInputValue] = useState('')
  const [highlightIndex, setHighlightIndex] = useState(0)
  /** true, пока пользователь редактирует текст: только тогда текст фильтрует список. */
  const [editing, setEditing] = useState(false)
  const containerRef = useRef<HTMLDivElement | null>(null)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const listRef = useRef<HTMLDivElement | null>(null)

  const selectedOption = useMemo(
    () => options.find((option) => option.value === value) ?? null,
    [options, value],
  )

  // Пока список закрыт, в поле показывается подтверждённое значение
  useEffect(() => {
    if (!open) {
      setInputValue(selectedOption ? selectedOption.label : (noneLabel ?? ''))
      setEditing(false)
    }
  }, [open, selectedOption, noneLabel])

  const noneLabel_ = noneLabel
  const filter = editing ? inputValue.trim().toLowerCase() : ''
  const filteredOptions = useMemo(() => {
    const none: ComboboxOption | null = noneLabel_ ? { value: '', label: noneLabel_ } : null
    const base = options.filter((option) => matchesFilter(option, filter))
    if (none && matchesFilter(none, filter)) {
      return [none, ...base]
    }
    return base
  }, [options, filter, noneLabel_])

  /** Автодополнение: первый пункт, чей текст начинается с введённого. */
  const suggestion =
    filter !== '' && !filter.includes(' ')
      ? (filteredOptions.find(
          (option) =>
            option.value !== '' &&
            option.label.toLowerCase().startsWith(filter) &&
            option.label.toLowerCase() !== filter,
        ) ?? null)
      : null

  /** Индекс выбранного значения в отфильтрованном списке; -1, если не выбрано. */
  const selectedFilterIndex = filteredOptions.findIndex((option) => option.value === (value ?? ''))

  useEffect(() => {
    if (highlightIndex >= filteredOptions.length) {
      setHighlightIndex(0)
    }
  }, [filteredOptions.length, highlightIndex])

  useEffect(() => {
    const item = listRef.current?.children[highlightIndex] as HTMLElement | undefined
    item?.scrollIntoView({ block: 'nearest' })
  }, [highlightIndex, open])

  const select = (option: ComboboxOption): void => {
    onChangeValue(option.value)
    setInputValue(option.label)
    setEditing(false)
    setOpen(false)
  }

  const handleBlur = (event: React.FocusEvent<HTMLInputElement>): void => {
    if (containerRef.current?.contains(event.relatedTarget as Node)) {
      return
    }
    setOpen(false)
    if (!editing) {
      return
    }
    const exact =
      filter !== ''
        ? filteredOptions.find((option) => option.label.toLowerCase() === filter)
        : undefined
    if (exact) {
      onChangeValue(exact.value)
      setInputValue(exact.label)
      return
    }
    if (filter === '') {
      onChangeValue('')
      setInputValue(noneLabel ?? '')
      return
    }
    // Ничего не совпало — возвращаем прежнее значение
    setInputValue(selectedOption ? selectedOption.label : (noneLabel ?? ''))
  }

  const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>): void => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      if (!open || filteredOptions.length === 0) {
        setOpen(true)
        return
      }
      const delta = event.key === 'ArrowDown' ? 1 : -1
      setHighlightIndex(
        (index) => (index + delta + filteredOptions.length) % filteredOptions.length,
      )
      return
    }
    if (event.key === 'Enter') {
      event.preventDefault()
      const highlighted = filteredOptions[highlightIndex]
      if (open && highlighted) {
        select(highlighted)
      }
      return
    }
    if (event.key === 'Tab' && suggestion && open) {
      event.preventDefault()
      setInputValue(suggestion.label)
      return
    }
    if (event.key === 'Escape') {
      setOpen(false)
      inputRef.current?.blur()
    }
  }

  const showSuggestion = open && suggestion !== null && suggestion.label !== inputValue

  return (
    <div className="relative" ref={containerRef}>
      {showSuggestion ? (
        <div
          aria-hidden
          className="pointer-events-none absolute inset-y-0 left-0 right-0 z-10 flex items-center px-3 text-sm"
        >
          <span className="invisible whitespace-pre">{inputValue}</span>
          <span className="whitespace-pre text-muted-foreground">
            {suggestion.label.slice(inputValue.length)}
          </span>
        </div>
      ) : null}
      <Input
        id={id}
        ref={inputRef}
        role="combobox"
        aria-label={ariaLabel}
        autoComplete="off"
        disabled={disabled}
        placeholder={placeholder}
        value={inputValue}
        aria-expanded={open}
        onChange={(event) => {
          setInputValue(event.target.value)
          setEditing(true)
          setOpen(true)
          setHighlightIndex(0)
        }}
        onFocus={() => {
          setOpen(true)
          setInputValue(selectedOption ? selectedOption.label : '')
          setEditing(false)
          // При открытии подсвечиваем и показываем текущее значение
          setHighlightIndex(selectedFilterIndex >= 0 ? selectedFilterIndex : 0)
          // Выделяем текст: ввод с клавиатуры сразу заменяет его
          requestAnimationFrame(() => inputRef.current?.select())
        }}
        onClick={() => {
          // Повторный клик по сфокусированному полю снова открывает список
          if (!open) {
            setOpen(true)
          }
        }}
        onBlur={handleBlur}
        onKeyDown={handleKeyDown}
      />
      {open ? (
        <div
          ref={listRef}
          role="listbox"
          className="absolute top-full z-20 mt-1 w-full overflow-y-auto rounded-md border border-input bg-background shadow-md"
          style={{ maxHeight: MAX_VISIBLE_OPTIONS * OPTION_HEIGHT_PX }}
        >
          {filteredOptions.length === 0 ? (
            <div className="px-3 py-2 text-sm text-muted-foreground">Ничего не найдено</div>
          ) : (
            filteredOptions.map((option, index) => {
              const isSelected = option.value === (value ?? '')
              return (
                <button
                  key={option.value === '' ? '__none__' : option.value}
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  className={cn(
                    'flex h-9 w-full items-center justify-between gap-2 px-3 text-left text-sm',
                    index === highlightIndex && 'bg-accent text-accent-foreground',
                    isSelected && 'bg-green-100 font-medium text-green-900',
                  )}
                  onMouseDown={(event) => event.preventDefault()}
                  onMouseEnter={() => setHighlightIndex(index)}
                  onClick={() => select(option)}
                >
                  <span className="truncate">{option.label}</span>
                  {option.hint ? (
                    <span className="shrink-0 text-xs text-muted-foreground">{option.hint}</span>
                  ) : null}
                </button>
              )
            })
          )}
        </div>
      ) : null}
    </div>
  )
}
