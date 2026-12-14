import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { ensureSessionToken } from '@/api/token'
import { appearanceApi } from '@/entities/appearance/api'
import type {
  UpdateAppearanceRequest,
  UpdateUserAppearanceRequest,
} from '@/entities/appearance/types'

export function useAppearanceQuery() {
  return useQuery({
    queryKey: queryKeys.appearance,
    queryFn: appearanceApi.get,
    staleTime: 5 * 60 * 1000,
  })
}

export function useAppearanceLogoQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.appearanceLogo,
    queryFn: appearanceApi.getLogoBlob,
    staleTime: 5 * 60 * 1000,
    retry: false,
    enabled,
  })
}

export function useAppearanceFaviconQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.appearanceFavicon,
    queryFn: appearanceApi.getFaviconBlob,
    staleTime: 5 * 60 * 1000,
    retry: false,
    enabled,
  })
}

export function useUpdateAppearanceMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UpdateAppearanceRequest) => appearanceApi.update(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearance })
    },
  })
}

export function useUserAppearanceQuery() {
  return useQuery({
    queryKey: queryKeys.userAppearance,
    queryFn: async () => {
      // Без токена (например, при выходе) сразу ошибка вместо 401 в сети.
      ensureSessionToken()
      return appearanceApi.getMe()
    },
    staleTime: 5 * 60 * 1000,
  })
}

export function useUpdateUserAppearanceMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UpdateUserAppearanceRequest) => appearanceApi.updateMe(payload),
    onSuccess: async (data) => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.userAppearance })
      await queryClient.setQueryData(queryKeys.userAppearance, data)
    },
  })
}

export function useUploadLogoMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => appearanceApi.uploadLogo(file),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearance, exact: true })
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearanceLogo })
    },
  })
}

export function useRemoveLogoMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: appearanceApi.removeLogo,
    onSuccess: async () => {
      // exact: чтобы не задеть blob-запросы логотипа/favicon (иначе лишний 404-рефетч).
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearance, exact: true })
      // Старый blob нужно убрать из кэша сразу, а не после перезагрузки страницы.
      queryClient.removeQueries({ queryKey: queryKeys.appearanceLogo })
    },
  })
}

export function useUploadFaviconMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => appearanceApi.uploadFavicon(file),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearance, exact: true })
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearanceFavicon })
    },
  })
}

export function useRemoveFaviconMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: appearanceApi.removeFavicon,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.appearance, exact: true })
      queryClient.removeQueries({ queryKey: queryKeys.appearanceFavicon })
    },
  })
}
