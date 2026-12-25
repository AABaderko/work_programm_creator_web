import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SaveStatusIndicator } from './save-status-indicator'
import { notifySaveError, notifySaved, notifySaving, resetSaveStatus } from './save-status-store'

describe('SaveStatusIndicator', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    resetSaveStatus()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('скрыт, пока сохранение не выполняется', () => {
    render(<SaveStatusIndicator />)

    const indicator = screen.getByRole('status')
    expect(indicator.className).toContain('opacity-0')
    expect(indicator.className).not.toContain('opacity-100')
    expect(screen.queryByText('Сохранение…')).toBeNull()
    expect(screen.queryByText('Сохранено')).toBeNull()
  })

  it('показывает «Сохранение», затем «Сохранено» и скрывается через 2 секунды', () => {
    render(<SaveStatusIndicator />)

    act(() => {
      notifySaving()
    })
    expect(screen.getByRole('status').className).toContain('opacity-100')
    expect(screen.getByText('Сохранение…')).not.toBeNull()

    act(() => {
      notifySaved()
    })
    expect(screen.getByText('Сохранено')).not.toBeNull()

    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(screen.queryByText('Сохранено')).toBeNull()
    expect(screen.getByRole('status').className).toContain('opacity-0')
  })

  it('при повторном успешном сохранении отсчёт скрытия начинается заново', () => {
    render(<SaveStatusIndicator />)

    act(() => {
      notifySaving()
    })
    act(() => {
      notifySaved()
    })
    act(() => {
      vi.advanceTimersByTime(1500)
    })
    act(() => {
      notifySaving()
    })
    act(() => {
      notifySaved()
    })
    act(() => {
      vi.advanceTimersByTime(1500)
    })
    expect(screen.getByText('Сохранено')).toBeVisible()

    act(() => {
      vi.advanceTimersByTime(500)
    })
    expect(screen.queryByText('Сохранено')).toBeNull()
  })

  it('при параллельных сохранениях «Сохранено» показывается после последнего', () => {
    render(<SaveStatusIndicator />)

    act(() => {
      notifySaving()
    })
    act(() => {
      notifySaving()
    })
    act(() => {
      notifySaved()
    })
    expect(screen.getByText('Сохранение…')).not.toBeNull()

    act(() => {
      notifySaved()
    })
    expect(screen.getByText('Сохранено')).not.toBeNull()

    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(screen.queryByText('Сохранено')).toBeNull()
  })

  it('ошибка при параллельных сохранениях показывается сразу, итог успешных — «Сохранено»', () => {
    render(<SaveStatusIndicator />)

    act(() => {
      notifySaving()
    })
    act(() => {
      notifySaving()
    })
    act(() => {
      notifySaveError()
    })
    expect(screen.getByText('Ошибка сохранения')).not.toBeNull()

    act(() => {
      notifySaved()
    })
    expect(screen.getByText('Сохранено')).not.toBeNull()

    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(screen.queryByText('Сохранено')).toBeNull()
  })

  it('показывает ошибку сохранения и скрывает её через 4 секунды', () => {
    render(<SaveStatusIndicator />)

    act(() => {
      notifySaveError()
    })
    expect(screen.getByText('Ошибка сохранения')).not.toBeNull()

    act(() => {
      vi.advanceTimersByTime(4000)
    })
    expect(screen.queryByText('Ошибка сохранения')).toBeNull()
  })
})
