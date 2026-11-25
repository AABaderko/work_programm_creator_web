import axios from 'axios'
import { env } from '@/shared/config/env'
import { tokenStorage } from '@/api/token'

/** Единственный HTTP-клиент приложения. */
export const apiClient = axios.create({
  baseURL: env.apiUrl,
})

apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.get()
  if (token) config.headers.Authorization = `Bearer ${token}`
  // FormData должен отправляться без Content-Type: браузер сам добавит boundary.
  // axios после интерцепторов подставляет application/x-www-form-urlencoded,
  // поэтому явно обнуляем заголовок, чтобы multipart не сломался.
  if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
    config.headers.setContentType(null)
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (
      axios.isAxiosError(error) &&
      error.response?.status === 401 &&
      tokenStorage.get() !== null
    ) {
      tokenStorage.clear()
      if (!window.location.pathname.startsWith('/login')) {
        window.location.assign('/login')
      }
    }
    return Promise.reject(error)
  },
)
