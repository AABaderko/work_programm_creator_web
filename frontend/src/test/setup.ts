import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

// Radix Select вызывает scrollIntoView, которого нет в JSDOM.
if (typeof Element.prototype.scrollIntoView !== 'function') {
  Object.defineProperty(Element.prototype, 'scrollIntoView', { value: () => undefined })
}

afterEach(() => {
  cleanup()
  try {
    window.localStorage?.clear()
  } catch {
    // В окружении без localStorage используется in-memory хранилище токена.
  }
})
