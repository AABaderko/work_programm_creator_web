import { apiClient } from '@/api/client'
import type {
  ChangePasswordRequest,
  CreateUserRequest,
  UpdateUserRequest,
  User,
  UserListResponse,
  UserQuery,
} from '@/entities/user/types'

export const userApi = {
  list: async (params: UserQuery): Promise<UserListResponse> =>
    (await apiClient.get<UserListResponse>('/users', { params })).data,
  changePassword: async (payload: ChangePasswordRequest): Promise<void> =>
    (await apiClient.post('/users/me/password', payload)).data,

  create: async (payload: CreateUserRequest): Promise<User> =>
    (await apiClient.post<User>('/users', payload)).data,

  update: async (id: string, payload: UpdateUserRequest): Promise<User> =>
    (await apiClient.patch<User>(`/users/${id}`, payload)).data,

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/users/${id}`)
  },
}
