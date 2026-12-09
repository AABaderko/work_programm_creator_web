import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { aiSettingsApi } from '@/entities/aiSettings/api'
import type { AiProviderRequest, UpdateAiSettingsRequest } from '@/entities/aiSettings/types'
export function useAiSettingsQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.aiSettings,
    queryFn: () => aiSettingsApi.get(),
    enabled,
  })
}
export function useAiModelsQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.aiModels,
    queryFn: () => aiSettingsApi.models(),
    enabled,
  })
}
export function useUpdateAiSettingsMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UpdateAiSettingsRequest) => aiSettingsApi.update(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.aiSettings })
    },
  })
}
export function useAiModelsMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: AiProviderRequest) => aiSettingsApi.models(payload),
    onSuccess: async (models) => {
      queryClient.setQueryData(queryKeys.aiModels, models)
    },
  })
}
export function useAiTestMutation() {
  return useMutation({
    mutationFn: (payload: AiProviderRequest) => aiSettingsApi.test(payload),
  })
}
