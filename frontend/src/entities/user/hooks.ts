import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { userApi } from '@/entities/user/api'
import type {
  ChangePasswordRequest,
  CreateUserRequest,
  UpdateUserRequest,
  UserQuery,
} from '@/entities/user/types'

/**
 * Список пользователей. `enabled` позволяет не запрашивать его без права `users:read`
 * (например, при выборе председателя ЦМК или заведующего отделением).
 */
export function useUsersQuery(params: UserQuery, enabled = true) {
  return useQuery({
    queryKey: queryKeys.userList(params),
    queryFn: () => userApi.list(params),
    placeholderData: keepPreviousData,
    enabled,
  })
}

export function useCreateUserMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateUserRequest) => userApi.create(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.users })
    },
  })
}

export function useUpdateUserMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateUserRequest }) =>
      userApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.users })
      await queryClient.invalidateQueries({ queryKey: queryKeys.session })
    },
  })
}

export function useDeleteUserMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => userApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.users })
    },
  })
}

export function useChangePasswordMutation() {
  return useMutation({
    mutationFn: (payload: ChangePasswordRequest) => userApi.changePassword(payload),
  })
}
