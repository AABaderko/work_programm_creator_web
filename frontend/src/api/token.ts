const ACCESS_TOKEN_KEY = 'wpc.access_token'

interface TokenStore {
  getItem(key: string): string | null
  setItem(key: string, value: string): void
  removeItem(key: string): void
}

const memoryStore = new Map<string, string>()

const fallbackStore: TokenStore = {
  getItem: (key) => memoryStore.get(key) ?? null,
  setItem: (key, value) => {
    memoryStore.set(key, value)
  },
  removeItem: (key) => {
    memoryStore.delete(key)
  },
}

function getStore(): TokenStore {
  try {
    if (window.localStorage && typeof window.localStorage.getItem === 'function') {
      return window.localStorage
    }
  } catch {
    // Окружение без localStorage (например, некоторые тестовые окружения).
  }
  return fallbackStore
}

export const tokenStorage = {
  get(): string | null {
    return getStore().getItem(ACCESS_TOKEN_KEY)
  },
  set(token: string): void {
    getStore().setItem(ACCESS_TOKEN_KEY, token)
  },
  clear(): void {
    getStore().removeItem(ACCESS_TOKEN_KEY)
  },
}

/** Для queryFn авторизованных запросов: без токена сразу ошибка вместо 401 в сети.
 *  Нужно при выходе: React Query перезапрашивает активные запросы, а токена уже нет. */
export function ensureSessionToken(): void {
  if (tokenStorage.get() === null) {
    throw new Error('Нет активной сессии')
  }
}
