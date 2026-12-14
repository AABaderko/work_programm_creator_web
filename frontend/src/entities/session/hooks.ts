import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { ensureSessionToken, tokenStorage } from '@/api/token'
import { sessionApi } from '@/entities/session/api'
import type { LoginCredentials } from '@/entities/session/types'

export function useMeQuery() {
  return useQuery({
    queryKey: queryKeys.session,
    queryFn: async () => {
      // Без токена (например, при выходе) сразу ошибка вместо 401 в сети.
      ensureSessionToken()
      return sessionApi.me()
    },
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
      // Личные настройки прежнего пользователя больше не актуальны: сбрасываем их,
      // чтобы тема нового пользователя применилась сразу, без перезагрузки страницы.
      await queryClient.invalidateQueries({ queryKey: queryKeys.userAppearance })
      await queryClient.invalidateQueries({ queryKey: queryKeys.session })
    },
  })
}

export function useLogoutMutation() {
  const queryClient = useQueryClient()
  const resetCache = async (): Promise<void> => {
    tokenStorage.clear()
    // resetQueries, а не clear(): clear() не сбрасывает данные смонтированных
    // наблюдателей (например, тему прежнего пользователя в ThemeApplier), а
    // resetQueries возвращает их в начальное состояние.
    // refetchType: 'none' — без немедленного перезапроса, чтобы не гонять
    // авторизованные запросы в 401 после удаления токена; публичные данные
    // сайта перезапрашиваем отдельно.
    await queryClient.resetQueries()
    await queryClient.invalidateQueries({ queryKey: queryKeys.appearance, exact: true })
  }
  return useMutation({
    mutationFn: sessionApi.logout,
    onSuccess: () => resetCache(),
    onError: () => resetCache(),
  })
}
