import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { tokenStorage } from '@/api/token'
import { sessionApi } from '@/entities/session/api'
import type { LoginCredentials } from '@/entities/session/types'

export function useMeQuery() {
  return useQuery({
    queryKey: queryKeys.session,
    queryFn: sessionApi.me,
    enabled: tokenStorage.get() !== null,
    retry: false,
    staleTime: 5 * 60 * 1000,
  })
}

export function useLoginMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (credentials: LoginCredentials) => sessionApi.login(credentials),
    onSuccess: async (tokens) => {
      tokenStorage.set(tokens.access_token)
      await queryClient.invalidateQueries({ queryKey: queryKeys.session })
    },
  })
}

export function useLogoutMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: sessionApi.logout,
    onSuccess: async () => {
      tokenStorage.clear()
      queryClient.clear()
    },
    onError: () => {
      tokenStorage.clear()
      queryClient.clear()
    },
  })
}
