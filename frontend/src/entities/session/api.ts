import { apiClient } from '@/api/client'
import type { User } from '@/entities/user/types'
import type { LoginCredentials, TokenResponse } from '@/entities/session/types'

export const sessionApi = {
  login: async (credentials: LoginCredentials): Promise<TokenResponse> => {
    const body = new URLSearchParams({
      username: credentials.login,
      password: credentials.password,
    })
    return (
      await apiClient.post<TokenResponse>('/auth/jwt/login', body.toString(), {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })
    ).data
  },

  me: async (): Promise<User> => (await apiClient.get<User>('/users/me')).data,

  logout: async (): Promise<void> => {
    await apiClient.post('/auth/jwt/logout')
  },
}
