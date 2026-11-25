import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { baseSectionApi } from '@/entities/baseSection/api'
import type {
  CreateBaseSectionRequest,
  UpdateBaseSectionRequest,
} from '@/entities/baseSection/types'

export function useBaseSectionsQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.baseSections,
    queryFn: baseSectionApi.list,
    enabled,
    staleTime: 5 * 60 * 1000,
  })
}

export function useCreateBaseSectionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateBaseSectionRequest) => baseSectionApi.create(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.baseSections })
    },
  })
}

export function useUpdateBaseSectionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: UpdateBaseSectionRequest }) =>
      baseSectionApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.baseSections })
    },
  })
}

export function useDeleteBaseSectionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => baseSectionApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.baseSections })
    },
  })
}
