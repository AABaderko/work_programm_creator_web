import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { useLocalStorageState } from '@/shared/lib/useLocalStorageState'

// В тестовом окружении jsdom проекта window.localStorage недоступен,
// поэтому подставляем in-memory заглушку с тем же контрактом Storage.
const storage = new Map<string, string>()
const localStorageStub: Storage = {
  get length(): number {
    return storage.size
  },
  clear(): void {
    storage.clear()
  },
  getItem(key: string): string | null {
    return storage.has(key) ? (storage.get(key) ?? null) : null
  },
  key(index: number): string | null {
    return [...storage.keys()][index] ?? null
  },
  removeItem(key: string): void {
    storage.delete(key)
  },
  setItem(key: string, value: string): void {
    storage.set(key, value)
  },
}

describe('useLocalStorageState', () => {
  beforeEach(() => {
    Object.defineProperty(window, 'localStorage', {
      configurable: true,
      value: localStorageStub,
    })
  })

  afterEach(() => {
    storage.clear()
  })

  it('возвращает fallback, когда в хранилище ничего не сохранено', () => {
    const { result } = renderHook(() => useLocalStorageState('test-key', 5))
    expect(result.current[0]).toBe(5)
  })

  it('сохраняет значение и восстанавливает его после повторного монтирования', () => {
    const first = renderHook(() => useLocalStorageState<string | null>('test-key', null))
    act(() => {
      first.result.current[1]('abc')
    })
    expect(first.result.current[0]).toBe('abc')

    const second = renderHook(() => useLocalStorageState<string | null>('test-key', null))
    expect(second.result.current[0]).toBe('abc')
  })

  it('поддерживает функциональные обновления', () => {
    const { result } = renderHook(() => useLocalStorageState('counter', 1))
    act(() => {
      result.current[1]((prev) => prev + 2)
    })
    expect(result.current[0]).toBe(3)
  })

  it('заменяет повреждённый JSON на fallback', () => {
    storage.set('test-key', '{не json')
    const { result } = renderHook(() => useLocalStorageState('test-key', 'по умолчанию'))
    expect(result.current[0]).toBe('по умолчанию')
  })

  it('заменяет значение, не прошедшее валидацию, на fallback', () => {
    storage.set('test-key', '"не число"')
    const { result } = renderHook(() =>
      useLocalStorageState<number | null>('test-key', null, {
        validate: (value): value is number => typeof value === 'number' && Number.isInteger(value),
      }),
    )
    expect(result.current[0]).toBe(null)
  })
})
