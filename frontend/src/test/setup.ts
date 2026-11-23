import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

afterEach(() => {
  cleanup()
  try {
    window.localStorage?.clear()
  } catch {
    // В окружении без localStorage используется in-memory хранилище токена.
  }
})
